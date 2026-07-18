
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty,
    ListProperty,
    NumericProperty,
    ObjectProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.modalview import ModalView
from kivy.uix.recycleview.views import RecycleDataViewBehavior
from kivy.uix.screenmanager import Screen, ScreenManager

Window.clearcolor = (0.97, 0.98, 1, 1)


def money(value: float) -> str:
    value = float(value or 0)
    return f"{value:,.0f} Ar".replace(",", " ")


class GoalStore:
    def __init__(self, path: str):
        self.path = path
        self.data = {"goals": []}
        self.load()

    def load(self):
        if not os.path.exists(self.path):
            self.save()
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                self.data = json.load(f)
            if "goals" not in self.data:
                self.data = {"goals": []}
        except Exception:
            self.data = {"goals": []}
            self.save()

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def list_goals(self):
        return self.data["goals"]

    def create_goal(self, name: str, target: float, icon: str, color: list[float]):
        goal = {
            "id": str(uuid.uuid4()),
            "name": name.strip(),
            "target": float(target),
            "saved": 0.0,
            "icon": icon,
            "color": color,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "transactions": [],
        }
        self.data["goals"].insert(0, goal)
        self.save()
        return goal

    def get_goal(self, goal_id: str):
        for goal in self.data["goals"]:
            if goal["id"] == goal_id:
                return goal
        return None

    def add_transaction(self, goal_id: str, amount: float, tx_type: str, note: str = ""):
        goal = self.get_goal(goal_id)
        if not goal:
            return False, "Objectif introuvable."

        amount = float(amount)
        if amount <= 0:
            return False, "Le montant doit être supérieur à zéro."

        if tx_type == "withdraw" and amount > goal["saved"]:
            return False, "Le retrait dépasse le montant économisé."

        delta = amount if tx_type == "deposit" else -amount
        goal["saved"] = max(0.0, float(goal["saved"]) + delta)
        goal["transactions"].insert(
            0,
            {
                "id": str(uuid.uuid4()),
                "type": tx_type,
                "amount": amount,
                "note": note.strip(),
                "date": datetime.now().isoformat(timespec="seconds"),
            },
        )
        self.save()
        return True, "Transaction enregistrée."

    def delete_goal(self, goal_id: str):
        before = len(self.data["goals"])
        self.data["goals"] = [g for g in self.data["goals"] if g["id"] != goal_id]
        changed = len(self.data["goals"]) != before
        if changed:
            self.save()
        return changed


class GoalCard(RecycleDataViewBehavior, BoxLayout):
    goal_id = StringProperty("")
    name = StringProperty("")
    icon = StringProperty("🎯")
    saved_text = StringProperty("")
    target_text = StringProperty("")
    remaining_text = StringProperty("")
    progress = NumericProperty(0)
    color = ListProperty([0.4, 0.5, 1, 1])

    def refresh_view_attrs(self, rv, index, data):
        self.index = index
        return super().refresh_view_attrs(rv, index, data)

    def open_goal(self):
        App.get_running_app().open_goal(self.goal_id)


class DashboardScreen(Screen):
    goals_data = ListProperty([])

    def on_pre_enter(self, *args):
        Clock.schedule_once(self._delayed_refresh, 0)


    def _delayed_refresh(self, dt):
        self.refresh()

    def refresh(self):
        if "goal_list" not in self.ids:
            Clock.schedule_once(self._delayed_refresh, 0)
            return

        app = App.get_running_app()
        goals = app.store.list_goals()

        data = []
        total_saved = 0.0
        total_target = 0.0

        for goal in goals:
            saved = float(goal.get("saved", 0))
            target = float(goal.get("target", 0))

            total_saved += saved
            total_target += target

            progress = min(
                100,
                (saved / target * 100) if target > 0 else 0,
            )

            remaining = max(0, target - saved)

            data.append(
                {
                    "goal_id": goal["id"],
                    "name": goal["name"],
                    "icon": goal.get("icon", "🎯"),
                    "saved_text": money(saved),
                    "target_text": f"sur {money(target)}",
                    "remaining_text": f"Encore {money(remaining)}",
                    "progress": progress,
                    "color": goal.get(
                        "color",
                        [0.4, 0.5, 1, 1],
                    ),
                }
            )

        self.goals_data = data
        self.ids.goal_list.data = data
        self.ids.total_saved.text = money(total_saved)
        self.ids.goal_count.text = str(len(goals))

        global_progress = (
            total_saved / total_target * 100
            if total_target > 0
            else 0
        )

        self.ids.global_progress.value = min(
            100,
            global_progress,
        )

        self.ids.global_percent.text = (
            f"{global_progress:.0f}%"
        )

        self.ids.empty_state.opacity = (
            1 if not goals else 0
        )

        self.ids.empty_state.disabled = bool(goals)


class GoalDetailScreen(Screen):
    goal_id = StringProperty("")
    goal_name = StringProperty("")
    goal_icon = StringProperty("🎯")
    saved_text = StringProperty("")
    target_text = StringProperty("")
    remaining_text = StringProperty("")
    percent_text = StringProperty("0%")
    progress = NumericProperty(0)
    tx_data = ListProperty([])

    def on_pre_enter(self, *args):
        self.refresh()

    def refresh(self):
        app = App.get_running_app()
        goal = app.store.get_goal(self.goal_id)
        if not goal:
            return

        saved = float(goal["saved"])
        target = float(goal["target"])
        remaining = max(0, target - saved)
        progress = min(100, (saved / target * 100) if target > 0 else 0)

        self.goal_name = goal["name"]
        self.goal_icon = goal.get("icon", "🎯")
        self.saved_text = money(saved)
        self.target_text = money(target)
        self.remaining_text = money(remaining)
        self.percent_text = f"{progress:.0f}%"
        self.progress = progress

        txs = []
        for tx in goal.get("transactions", []):
            date_obj = datetime.fromisoformat(tx["date"])
            deposit = tx["type"] == "deposit"
            sign = "+" if deposit else "−"
            txs.append(
                {
                    "tx_icon": "↗" if deposit else "↙",
                    "tx_title": "Dépôt" if deposit else "Retrait",
                    "tx_amount": f"{sign}{money(tx['amount'])}",
                    "tx_date": date_obj.strftime("%d/%m/%Y à %H:%M"),
                    "tx_note": tx.get("note") or "Aucune note",
                    "tx_positive": deposit,
                }
            )

        self.tx_data = txs
        self.ids.tx_list.data = txs
        self.ids.no_tx.opacity = 1 if not txs else 0


class TransactionRow(RecycleDataViewBehavior, BoxLayout):
    tx_icon = StringProperty("")
    tx_title = StringProperty("")
    tx_amount = StringProperty("")
    tx_date = StringProperty("")
    tx_note = StringProperty("")
    tx_positive = BooleanProperty(True)

    def refresh_view_attrs(self, rv, index, data):
        self.index = index
        return super().refresh_view_attrs(rv, index, data)


class AddGoalModal(ModalView):
    colors = [
        [0.34, 0.45, 0.95, 1],
        [0.98, 0.44, 0.54, 1],
        [0.99, 0.67, 0.25, 1],
        [0.24, 0.75, 0.61, 1],
        [0.58, 0.42, 0.92, 1],
    ]
    selected_color = ListProperty([0.34, 0.45, 0.95, 1])
    selected_icon = StringProperty("🎯")

    def choose_icon(self, icon):
        self.selected_icon = icon
        self.ids.icon_preview.text = icon

    def choose_color(self, color):
        self.selected_color = color

    def submit(self):
        name = self.ids.name_input.text.strip()
        target_text = self.ids.target_input.text.strip().replace(" ", "").replace(",", ".")
        error = ""

        if not name:
            error = "Donne un nom à ton objectif."
        else:
            try:
                target = float(target_text)
                if target <= 0:
                    raise ValueError
            except ValueError:
                error = "Entre un montant valide."

        if error:
            self.ids.error_label.text = error
            return

        app = App.get_running_app()
        app.store.create_goal(name, target, self.selected_icon, self.selected_color)
        self.dismiss()
        app.root.get_screen("dashboard").refresh()


class TransactionModal(ModalView):
    goal_id = StringProperty("")
    tx_type = StringProperty("deposit")
    title_text = StringProperty("Ajouter un dépôt")
    action_text = StringProperty("Déposer")

    def submit(self):
        amount_text = self.ids.amount_input.text.strip().replace(" ", "").replace(",", ".")
        note = self.ids.note_input.text.strip()

        try:
            amount = float(amount_text)
        except ValueError:
            self.ids.error_label.text = "Entre un montant valide."
            return

        app = App.get_running_app()
        success, message = app.store.add_transaction(self.goal_id, amount, self.tx_type, note)
        if not success:
            self.ids.error_label.text = message
            return

        self.dismiss()
        detail = app.root.get_screen("goal_detail")
        detail.refresh()
        app.root.get_screen("dashboard").refresh()


class ConfirmDeleteModal(ModalView):
    goal_id = StringProperty("")

    def confirm(self):
        app = App.get_running_app()
        app.store.delete_goal(self.goal_id)
        self.dismiss()
        app.root.current = "dashboard"
        app.root.get_screen("dashboard").refresh()


class SavingsApp(App):
    store: GoalStore

    def load_kv(self, filename=None):
        # Empêche Kivy de charger automatiquement savings.kv
        # avant l'initialisation de self.store.
        return None

    def build(self):
        self.title = "Tirelire Goals"

        self.store = GoalStore(
            os.path.join(
                self.user_data_dir,
                "savings_data.json",
            )
        )

        # Charge l'interface seulement après la création du store.
        return Builder.load_file("savings.kv")

    def on_start(self):
        self.root.current = "dashboard"

    def open_add_goal(self):
        AddGoalModal().open()

    def open_goal(self, goal_id):
        screen = self.root.get_screen("goal_detail")
        screen.goal_id = goal_id
        screen.refresh()
        self.root.current = "goal_detail"

    def open_transaction(self, goal_id, tx_type):
        is_deposit = tx_type == "deposit"

        modal = TransactionModal(
            goal_id=goal_id,
            tx_type=tx_type,
            title_text=(
                "Ajouter un dépôt"
                if is_deposit
                else "Faire un retrait"
            ),
            action_text=(
                "Déposer"
                if is_deposit
                else "Retirer"
            ),
        )

        modal.open()

    def open_delete(self, goal_id):
        ConfirmDeleteModal(goal_id=goal_id).open()

    def go_back(self):
        self.root.current = "dashboard"


if __name__ == "__main__":
    SavingsApp().run()

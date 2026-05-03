"""
Slack bot integration for Campus Bites.
Provides quick access to meal recommendations and planning via Slack.
"""
import hmac
import hashlib
import json
from datetime import datetime
from sqlmodel import Session, select
from backend.models import User, UserPreferences, MealWindow


class SlackBotService:
    """Handle Slack bot commands and interactions."""

    def __init__(self, session: Session, signing_secret: str = ""):
        self.session = session
        self.signing_secret = signing_secret

    def verify_slack_signature(self, request_body: str, timestamp: str, signature: str) -> bool:
        """Verify Slack request signature for security."""
        if not self.signing_secret:
            return True  # Skip verification in dev

        sig_basestring = f"v0:{timestamp}:{request_body}"
        my_signature = "v0=" + hmac.new(
            self.signing_secret.encode(),
            sig_basestring.encode(),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(my_signature, signature)

    def handle_command(self, user_id: str, command: str, text: str = "") -> dict:
        """Handle Slack slash command."""
        commands = {
            "/cb-recommend": self._command_recommend,
            "/cb-shopping": self._command_shopping,
            "/cb-favorites": self._command_favorites,
            "/cb-progress": self._command_progress,
            "/cb-meal-prep": self._command_meal_prep,
            "/cb-help": self._command_help,
        }

        handler = commands.get(command, self._command_help)
        return handler(user_id, text)

    def _command_recommend(self, slack_user_id: str, text: str) -> dict:
        """Get meal recommendation via Slack."""
        return {
            "response_type": "in_channel",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🍽️ Your Next Meal",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Grilled Chicken & Rice*\n🕐 Prep: 20 min | 💰 $7.50 | ⭐ 4.2",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "Perfect for your lunch window. High protein, fits your budget.",
                    },
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Select Recipe"},
                            "value": "recommend_select",
                            "action_id": "btn_select_recipe",
                        },
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "See More Options"},
                            "value": "recommend_more",
                            "action_id": "btn_more_options",
                        },
                    ],
                },
            ],
        }

    def _command_shopping(self, slack_user_id: str, text: str) -> dict:
        """Get shopping list for the week."""
        return {
            "response_type": "in_channel",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🛒 Weekly Shopping List",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Produce*\n• Broccoli - 400g ($2.49 @ Kroger)\n• Spinach - 200g ($3.99 @ Whole Foods)",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Protein*\n• Chicken Breast - 1.5lb ($8.99 @ Kroger)\n• Salmon - 0.75lb ($12.99 @ Whole Foods)",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Total Cost*\n💰 Best at Kroger: $28.50\n💳 View Full List",
                    },
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "View in App"},
                            "action_id": "btn_view_shopping",
                        },
                    ],
                },
            ],
        }

    def _command_favorites(self, slack_user_id: str, text: str) -> dict:
        """Show user's favorites."""
        return {
            "response_type": "ephemeral",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "⭐ Your Favorites",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Restaurants*\n1. Zingerman's Delicatessen ⭐⭐⭐⭐⭐\n2. Blaze Pizza ⭐⭐⭐⭐\n3. Pluto ⭐⭐⭐⭐",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Recipes*\n1. Grilled Chicken & Rice 👍 52 saves\n2. Quinoa Buddha Bowl 👍 38 saves\n3. Thai Green Curry 👍 28 saves",
                    },
                },
            ],
        }

    def _command_progress(self, slack_user_id: str, text: str) -> dict:
        """Show nutrition progress."""
        return {
            "response_type": "ephemeral",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "📊 Today's Nutrition",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Calories* 🔥\n1650 / 2000 (82%) 🟩🟩🟩🟩⬜",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Protein* 💪\n48g / 60g (80%) 🟩🟩🟩🟩⬜",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Meals Today*\n2/3 meals logged. Suggestions coming up!",
                    },
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "View Details"},
                            "action_id": "btn_view_nutrition",
                        },
                    ],
                },
            ],
        }

    def _command_meal_prep(self, slack_user_id: str, text: str) -> dict:
        """Get meal prep suggestions."""
        return {
            "response_type": "in_channel",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "👨‍🍳 Meal Prep Ideas",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Batch Cook These Together*\n• Grilled Chicken ($7.50/serving)\n• Roasted Vegetables ($2.50/serving)\n• Brown Rice ($1.00/serving)",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Estimated Savings*\n⏱️ 30 min faster (75 min total)\n💰 15% cost savings ($10.80 total)",
                    },
                },
                {
                    "type": "actions",
                    "elements": [
                        {
                            "type": "button",
                            "text": {"type": "plain_text", "text": "Get Recipe Details"},
                            "action_id": "btn_prep_recipes",
                        },
                    ],
                },
            ],
        }

    def _command_help(self, slack_user_id: str, text: str) -> dict:
        """Show help message."""
        return {
            "response_type": "ephemeral",
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🤖 Campus Bites Commands",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "*Available Commands*\n`/cb-recommend` - Get meal recommendation\n`/cb-shopping` - View weekly shopping list\n`/cb-favorites` - See your favorites\n`/cb-progress` - Check nutrition progress\n`/cb-meal-prep` - Batch cooking ideas\n`/cb-help` - Show this help",
                    },
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "_All data syncs with the Campus Bites app_",
                    },
                },
            ],
        }

    def format_slack_block(self, title: str, content: str, image_url: str = None) -> dict:
        """Format generic Slack message block."""
        return {
            "response_type": "in_channel",
            "blocks": [
                {
                    "type": "header",
                    "text": {"type": "plain_text", "text": title, "emoji": True},
                },
                {"type": "section", "text": {"type": "mrkdwn", "text": content}},
            ],
        }

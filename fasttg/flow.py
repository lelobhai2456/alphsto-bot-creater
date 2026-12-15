"""
fasttg.flow - Effortless multi-step conversation wizards and form handlers.
"""
from typing import List, Callable, Dict, Any, Optional
from telebot import TeleBot, types


class Conversation:
    """
    Manages active conversations and step chains with automatic cancellation handling.
    """
    def __init__(self, bot: TeleBot, cancel_cmd: str = "/cancel"):
        self.bot = bot
        self.cancel_cmd = cancel_cmd

    def start(
        self,
        message: types.Message,
        steps: List[Callable[[types.Message, Dict[str, Any]], Any]],
        context: Optional[Dict[str, Any]] = None,
        on_cancel: Optional[Callable[[types.Message], None]] = None
    ):
        """
        Starts a linear multi-step questionnaire or flow.
        
        Args:
            message: The message object sent to user (or received from user).
            steps: List of functions: `def step(msg, ctx): ...`
            context: Optional initial data dict passed across all steps.
            on_cancel: Callback triggered if user sends `/cancel`.
        """
        if not steps:
            return

        ctx = context if context is not None else {}
        current_step = steps[0]
        remaining_steps = steps[1:]

        def _step_wrapper(msg: types.Message):
            # Check for cancellation
            if msg.text and msg.text.strip().lower() == self.cancel_cmd.lower():
                if on_cancel:
                    on_cancel(msg)
                else:
                    self.bot.send_message(msg.chat.id, "❌ Action cancelled.")
                return

            # Execute current step function
            result = current_step(msg, ctx)

            # If user returned False explicitly, abort flow
            if result is False:
                return

            # If there are subsequent steps, continue the chain
            if remaining_steps:
                self.start(msg, remaining_steps, ctx, on_cancel=on_cancel)

        self.bot.register_next_step_handler(message, _step_wrapper)


# Convenience alias
Flow = Conversation

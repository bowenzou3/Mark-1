import requests


class AlertSystem:
	"""Telegram alert delivery with silent fallback when unconfigured."""

	def __init__(self, config):
		self.config = config

	def send(self, message: str) -> bool:
		if not (self.config.TELEGRAM_BOT_TOKEN and self.config.TELEGRAM_CHAT_ID):
			print(f"[Alert] {message}")
			return False
		response = requests.post(
			f"https://api.telegram.org/bot{self.config.TELEGRAM_BOT_TOKEN}/sendMessage",
			json={"chat_id": self.config.TELEGRAM_CHAT_ID, "text": message},
			timeout=self.config.REQUEST_TIMEOUT,
		)
		response.raise_for_status()
		return True

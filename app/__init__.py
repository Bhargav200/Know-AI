import logging
import logging.handlers
import os

# Configure root logger for the app: file + console
LOG_FILE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'server.log'))
handler = logging.handlers.RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=2, encoding='utf-8', delay=True)
formatter = logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s')
handler.setFormatter(formatter)
handler.setLevel(logging.INFO)
root = logging.getLogger()
if not root.handlers:
	root.setLevel(logging.INFO)
	root.addHandler(handler)
	console = logging.StreamHandler()
	console.setFormatter(formatter)
	root.addHandler(console)

logger = logging.getLogger("ai_agent_intern")


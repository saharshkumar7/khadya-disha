"""python -m app  ->  http://127.0.0.1:8765"""
import os

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.server:app", host="127.0.0.1", port=int(os.environ.get("PORT", "8765")), log_level="warning")

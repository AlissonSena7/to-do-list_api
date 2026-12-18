import uvicorn

from todo_list_api.main import app


def main() -> None:
    """Ponto de entrada CLI para iniciar a API via uvicorn."""
    uvicorn.run("todo_list_api.main:app", host="127.0.0.1", port=8000, reload=True)


__all__ = ["app", "main"]

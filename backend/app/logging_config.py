import logging
from contextvars import ContextVar

request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id() -> str | None:
    return request_id_ctx.get()


def set_request_id(request_id: str) -> None:
    request_id_ctx.set(request_id)


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id() or "-"  # type: ignore[attr-defined]
        return True


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format='level=%(levelname)s request_id=%(request_id)s logger=%(name)s msg="%(message)s"',
        force=True,
    )
    root = logging.getLogger()
    for handler in root.handlers:
        handler.addFilter(RequestIdFilter())

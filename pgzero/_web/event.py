"""pygame.event: an event type and a queue.

In the browser the page hands events to PGZeroGame.step() directly; the queue
is what mainloop() reads when the backend runs on its own.
"""

_queue = []


class Event:
    """An event of `type` with its attributes, as pygame.event.Event."""

    def __init__(self, type, dict=None, **attributes):
        self.type = type
        if dict:
            attributes = {**dict, **attributes}
        self.__dict__.update(attributes)

    @property
    def dict(self):
        return {k: v for k, v in self.__dict__.items() if k != "type"}

    def __repr__(self):
        return "<Event({} {})>".format(self.type, self.dict)


def post(event):
    _queue.append(event)


def get(*args, **kwargs):
    events = list(_queue)
    _queue.clear()
    return events


def clear(*args, **kwargs):
    _queue.clear()

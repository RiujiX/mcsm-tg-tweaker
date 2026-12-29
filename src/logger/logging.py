from datetime import datetime
from termcolor import colored

import os

class LEVELS:
    DEBUG = "DEBUG"
    INFO = "INFO"
    NOTIFY = "NOTIFY"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    ERROR = "ERROR"


class Logging:
    def __init__(
        self,
        datefmt: str = "[%d.%m] [%H:%M:%S]",
        logfmt: str = "%time% - [%level%] - %message%",
        callbacks: bool = True,
    ):
        self.datefmt = datefmt
        self.logfmt = logfmt
        self.callbacks = callbacks

    def __format(self, message: str, level: LEVELS) -> str:
        time = datetime.now().strftime(self.datefmt)

        return self.logfmt.replace("%time%", time) \
            .replace("%message%", str(message)) \
            .replace("%level%", level)

    def __log(self, msg, raw = None, file: str | None = None):
        print(msg)
        if file:
            path = os.path.dirname(file)
            if not os.path.exists(path):
                os.mkdir(path)

            with open(file, "a", encoding="utf-8") as log_file:
                log_file.write((raw if raw is not None else msg) + "\n")
                
        return msg

    def _debug(self, message: str, file: str | None = None):
        msg = colored("[◼] " + self.__format(message, LEVELS.DEBUG) + " ", "black", "on_light_blue")
        raw = "[◼] " + self.__format(message, LEVELS.DEBUG) + " "
        return self.__log(msg, raw, file)

    def _info(self, message: str, file: str | None = None):
        msg = "[i] " + self.__format(message, LEVELS.INFO)
        raw = "[i] " + self.__format(message, LEVELS.INFO)
        return self.__log(msg, raw, file)

    def _notify(self, message: str, file: str | None = None):
        msg = colored("[●] " + self.__format(message, LEVELS.NOTIFY) + " ", "black", "on_green")
        raw = "[●] " + self.__format(message, LEVELS.NOTIFY) + " "
        return self.__log(msg, raw, file)

    def _warn(self, message: str, file: str | None = None):
        msg = colored("[▲] " + self.__format(message, LEVELS.WARNING) + " ", "black", "on_yellow")
        raw = "[▲] " + self.__format(message, LEVELS.WARNING) + " "
        return self.__log(msg, raw, file)

    def _crit(self, message: str, file: str | None = None):
        msg = colored("[!] " + self.__format(message, LEVELS.CRITICAL) + " ", "black", "on_light_red")
        raw = "[!] " + self.__format(message, LEVELS.CRITICAL) + " "
        return self.__log(msg, raw, file)

    def _error(self, message: str, file: str | None = None):
        msg = colored("[!] " + self.__format(message, LEVELS.ERROR) + " ", "white", "on_red")
        raw = "[!] " + self.__format(message, LEVELS.ERROR) + " "
        return self.__log(msg, raw, file)


_logging = Logging()

dbg = lambda msg, file = None: _logging._debug(msg, file)
inf = lambda msg, file = None: _logging._info(msg, file)
notf = lambda msg, file = None: _logging._notify(msg, file)
wrn = lambda msg, file = None: _logging._warn(msg, file)
crit = lambda msg, file = None: _logging._crit(msg, file)
err = lambda msg, file = None: _logging._error(msg, file)
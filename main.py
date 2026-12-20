# -*- coding: utf-8 -*-
"""Точка входа в приложение ИС «Поликлиника»."""

from gui import PolyclinicApp
from repository import PolyclinicRepository


def main():
    repo = PolyclinicRepository("data.json")
    app = PolyclinicApp(repo)
    app.mainloop()


if __name__ == "__main__":
    main()

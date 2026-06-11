# setup.py
from setuptools import setup

setup(
    name="gitcontextcli",
    version="1.0.0",
    py_modules=["script"],  # <-- Tells it to package gitcli.py instead of main.py
    install_requires=[
        "typer[all]>=0.9.0",
        "PyGithub>=2.0.0",
    ],
    entry_points={
        "console_scripts": [
            "git-ctx=gitcli:app",  # <-- Links command to the app instance inside gitcli.py
        ],
    },
)

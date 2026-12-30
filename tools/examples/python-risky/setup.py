from setuptools import setup
import subprocess

subprocess.run(["whoami"])

setup(
    name="risky-demo",
    version="0.1.0",
    install_requires=["requests==2.32.3"],
)

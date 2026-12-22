from setuptools import setup, find_namespace_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="gitmen",
    version="0.5.0",
    description="CLI tool for managing GitHub projects, updating dependencies, and checking project statuses.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/lucasferreiralimax/gitmen",
    author="lucasferreiralimax",
    author_email="lucasferreiralimax@gmail.com",
    classifiers=[
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Build Tools",
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
        "Operating System :: Microsoft :: Windows",
        "Operating System :: POSIX",
        "Operating System :: MacOS",
        "Operating System :: Unix",
    ],
    python_requires=">=3.9",
    entry_points={
        "console_scripts": [
            "gitmen = gitmen.main:app",
        ],
    },
    packages=find_namespace_packages(include=["gitmen", "gitmen.*"]),
    include_package_data=True,
    package_data={
        "gitmen": ["translations/*.yml"],
    },
    install_requires=["python-i18n[YAML]", "inquirer", "rich", "pyperclip", "requests"],
    keywords="github cli projects dependencies",
)

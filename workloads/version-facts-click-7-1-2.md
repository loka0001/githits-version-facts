# Workload: Version-Pinned API Facts for pypi:click@7.1.2

Answer each question for exactly `pypi:click@7.1.2`. Other releases
of the same package may give different answers.

1. Does `Parameter.__init__` in `click/core.py` explicitly declare a parameter named `autocompletion`? Do not count `**kwargs`.
2. Does `Parameter.__init__` in `click/core.py` explicitly declare a parameter named `shell_complete`? Do not count `**kwargs`.
3. Does `click.Parameter.shell_complete` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
4. Does `click.echo` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
5. Does `click.get_terminal_size` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`click/core.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

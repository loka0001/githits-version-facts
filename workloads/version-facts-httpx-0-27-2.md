# Workload: Version-Pinned API Facts for pypi:httpx@0.27.2

Answer each question for exactly `pypi:httpx@0.27.2`. Other releases
of the same package may give different answers.

1. Does `Client.__init__` in `httpx/_client.py` explicitly declare a parameter named `app`? Do not count `**kwargs`.
2. Does `Client.__init__` in `httpx/_client.py` explicitly declare a parameter named `proxies`? Do not count `**kwargs`.
3. Does `httpx.Client.stream` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`httpx/_client.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

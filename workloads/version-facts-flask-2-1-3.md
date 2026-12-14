# Workload: Version-Pinned API Facts for pypi:flask@2.1.3

Answer each question for exactly `pypi:flask@2.1.3`. Other releases
of the same package may give different answers.

1. Does `send_file` in `flask/helpers.py` explicitly declare a parameter named `attachment_filename`? Do not count `**kwargs`.
2. Does `send_file` in `flask/helpers.py` explicitly declare a parameter named `cache_timeout`? Do not count `**kwargs`.
3. Does `flask.Markup` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
4. Does `flask.helpers.send_from_directory` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
5. Does `flask.json.JSONEncoder` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`flask/helpers.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

# Workload: Version-Pinned API Facts for pypi:werkzeug@2.2.3

Answer each question for exactly `pypi:werkzeug@2.2.3`. Other releases
of the same package may give different answers.

1. Does `Client.set_cookie` in `werkzeug/test.py` explicitly declare a parameter named `origin_only`? Do not count `**kwargs`.
2. Does `Client.set_cookie` in `werkzeug/test.py` explicitly declare a parameter named `server_name`? Do not count `**kwargs`.
3. Does `werkzeug.urls.url_parse` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
4. Does `werkzeug.urls.url_quote` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
5. Does `werkzeug.utils.secure_filename` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`werkzeug/test.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

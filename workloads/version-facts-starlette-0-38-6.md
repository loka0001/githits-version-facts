# Workload: Version-Pinned API Facts for pypi:starlette@0.38.6

Answer each question for exactly `pypi:starlette@0.38.6`. Other releases
of the same package may give different answers.

1. Does `TestClient.__init__` in `starlette/testclient.py` explicitly declare a parameter named `follow_redirects`? Do not count `**kwargs`.
2. Does `TestClient.__init__` in `starlette/testclient.py` explicitly declare a parameter named `raise_server_exceptions`? Do not count `**kwargs`.
3. Does `starlette.applications.Starlette.route` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
4. Does `starlette.middleware.wsgi.WSGIMiddleware` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`starlette/testclient.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

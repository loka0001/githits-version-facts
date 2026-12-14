# Workload: Version-Pinned API Facts for pypi:fastapi@0.115.0

Answer each question for exactly `pypi:fastapi@0.115.0`. Other releases
of the same package may give different answers.

1. Does `Query.__init__` in `fastapi/params.py` explicitly declare a parameter named `pattern`? Do not count `**kwargs`.
2. Does `Query.__init__` in `fastapi/params.py` explicitly declare a parameter named `strict`? Do not count `**kwargs`.
3. Does `fastapi.FastAPI.on_event` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
4. Does `fastapi.encoders.jsonable_encoder` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`fastapi/params.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

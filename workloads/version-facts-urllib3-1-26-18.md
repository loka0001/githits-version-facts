# Workload: Version-Pinned API Facts for pypi:urllib3@1.26.18

Answer each question for exactly `pypi:urllib3@1.26.18`. Other releases
of the same package may give different answers.

1. Does `Retry.__init__` in `urllib3/util/retry.py` explicitly declare a parameter named `backoff_jitter`? Do not count `**kwargs`.
2. Does `Retry.__init__` in `urllib3/util/retry.py` explicitly declare a parameter named `method_whitelist`? Do not count `**kwargs`.
3. Does `urllib3.util.retry.Retry.DEFAULT_ALLOWED_METHODS` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
4. Does `urllib3.util.retry.Retry.DEFAULT_METHOD_WHITELIST` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`urllib3/util/retry.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

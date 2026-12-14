# Workload: Version-Pinned API Facts for pypi:pydantic@1.10.13

Answer each question for exactly `pypi:pydantic@1.10.13`. Other releases
of the same package may give different answers.

1. Does `Field` in `pydantic/fields.py` explicitly declare a parameter named `allow_mutation`? Do not count `**kwargs`.
2. Does `Field` in `pydantic/fields.py` explicitly declare a parameter named `frozen`? Do not count `**kwargs`.
3. Does `pydantic.BaseModel.model_dump` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
4. Does `pydantic.field_validator` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?
5. Does `pydantic.validator` exist? That is, does importing the module part and then reading the remaining names as attributes succeed?

In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`pydantic/fields.py`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines.

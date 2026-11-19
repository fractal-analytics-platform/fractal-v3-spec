"""A mock of Fractal v3. It is not the implementation.

The specification is the documents in ``docs/`` and the models in
``fractal_spec``. This mock only shows that the shapes of the specification fit
together. It does few things, and it does them in the plain order of the
documents. Nothing here binds an implementation.

Each file is for one OME-Zarr version, ``_05`` or ``_1x``, and has one body that
a reader follows from top to bottom. The files repeat each other on purpose.

- ``framework``: what Fractal runs. It never imports ``tasks``.
- ``tasks``: what a task package ships. It never imports ``framework``.
- ``witnesses``: one script for each chapter of the specification.
"""

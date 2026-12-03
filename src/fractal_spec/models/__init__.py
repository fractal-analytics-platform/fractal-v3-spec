"""The shapes of the specification, one folder per chapter.

In each folder a module says where its shapes exist: ``common``, ``v0x``,
``v1x`` or ``db``.

A shape that has several forms names its form in one of two ways:

- A form that has one main value is a key with that value, for example
  ``{"step": "segment"}``, ``{"all": [...]}`` or ``{"parent_of": "image"}``.
- Forms that share their fields have one field that names the form. The field
  is ``type``. It is ``line`` or ``promise`` in a shape where ``type`` is the
  type of a node.
"""

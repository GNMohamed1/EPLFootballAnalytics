"""Exception hierarchy used by the pipeline.

Every error raised *deliberately* by the pipeline derives from
:class:`PipelineError`, so callers can catch one type to handle all expected
data problems while letting genuine programming errors propagate.
"""


class PipelineError(Exception):
    """Base class for all pipeline-specific errors."""


class SchemaError(PipelineError):
    """A source file is missing, or lacks columns the pipeline requires."""


class IntegrityError(PipelineError):
    """Keys fail to resolve, or a table violates its grain or foreign keys."""

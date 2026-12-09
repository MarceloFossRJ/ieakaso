class CvTailorError(Exception):
    """A failure the command reports on stderr, with the exit code it ends with."""

    exit_code = 2

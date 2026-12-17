"""Exit codes of `python -m ieakaso.cv_tailor`, and the error that carries one to stderr."""

OK = 0
PROBLEMS = 1  # the draft breaks its template or the Parsed CV (check, render)
UNUSABLE = 2  # something the command needs can't be found or used
OVERFLOW = 3  # the PDF would run over the page limit (render)


class CvTailorError(Exception):
    """A failure the command reports on stderr, with the exit code it ends with."""

    exit_code = UNUSABLE

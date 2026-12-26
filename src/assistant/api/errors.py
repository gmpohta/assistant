class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, issues=None):
        self.status = status
        self.code = code
        self.message = message
        self.issues = issues or []
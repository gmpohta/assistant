from .dto.article_dto import ValidationIssue

class ValidationError(Exception):
    def __init__(self, issues: list[ValidationIssue]):
        self.issues = issues
        super().__init__("\n".join(f"[{i.severity}] {i.code}: {i.message} "
                                   f"({i.where})" for i in issues))
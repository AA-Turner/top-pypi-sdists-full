"""Train upload progress on stderr; stdout remains machine-readable."""
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TaskProgressColumn


class UploadProgress:
    def __init__(self):
        self.console = Console(stderr=True)
        self.progress = Progress(SpinnerColumn(), TextColumn('{task.description}'),
                                 BarColumn(), TaskProgressColumn(),
                                 TextColumn('{task.fields[detail]}'), console=self.console)
        self.tasks = {}

    def __enter__(self):
        self.progress.start()
        return self

    def __exit__(self, *args):
        self.progress.stop()

    def update(self, phase, completed=0, total=None, detail=''):
        labels = {'packing': 'Packing tasks', 'upload': 'Uploading over SSH',
                  'staging': 'Validating staged tasks', 'copy': 'Saving to storage',
                  'verify': 'Verifying stored tasks', 'done': 'Storage complete'}
        label = labels.get(phase, phase)
        if phase not in self.tasks:
            if not self.console.is_terminal:
                self.console.print(label)
            self.tasks[phase] = self.progress.add_task(label, total=total, detail=detail)
        self.progress.update(self.tasks[phase], completed=completed, total=total, detail=detail)

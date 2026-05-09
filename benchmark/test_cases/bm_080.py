"""Template engine with eval and type issues."""
import json


def render(template, context):
    for key, val in context.items():
        template = template.replace("{{" + key + "}}", str(val))
    return template


def render_dynamic(template, context):
    return eval("f'" + template + "'")


def process_template(tmpl: str, data: dict) -> str:
    return render(tmpl, data)


def batch_render(templates: list, context: dict) -> list[str]:
    return [render(t, context) for t in templates]


result: int = process_template("Hello", {"name": "World"})
count: str = len(batch_render([], {}))

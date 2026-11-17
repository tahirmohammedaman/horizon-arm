"""Send models to the OCP CAD Viewer (VS Code extension or standalone ocp_viewer)."""

from ocp_vscode import Camera, get_port, port_check, show


def show_model(*objects, **options) -> bool:
    """show() with a readable message when no viewer is listening. True if shown."""
    port = get_port()
    if not port or not port_check(port):
        print(
            "No OCP CAD Viewer is listening. Open one, then run this again:\n"
            "  VS Code:  Ctrl+Shift+P -> 'OCP CAD Viewer: Open viewer'\n"
            "  Browser:  uv run python -m ocp_viewer  (then open http://127.0.0.1:3939/viewer)"
        )
        return False
    options.setdefault("reset_camera", Camera.KEEP)
    show(*objects, **options)
    return True

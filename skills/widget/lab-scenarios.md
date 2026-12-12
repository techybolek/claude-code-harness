# /widget lab scenarios

Run from ~/.claude (each section gets a fresh lab; your real widgets/ is copied, never touched):

    node scripts/lab/lab.mjs run skills/widget/lab-scenarios.md --tool widget --project ~/.claude --env WIDGET_PROJECT={project} --model haiku

## list shows the existing widgets
Type /widget and press enter. The output lists the widgets disk-hogs, memories, todos and uncommitted-changes.

## open and close an existing widget
Run /widget open uncommitted-changes. Main says it opened the widget in a pane beside Main. View that new pane in the pane list: it shows a panel titled uncommitted-changes with items or an empty state, and no Python traceback. Go back to the claude pane and run /widget close uncommitted-changes. The pane list no longer has that widget's pane.

## create a widget through the setup pane
Run /widget new demo list the files in the current folder. Main says setup opened in a pane beside Main. View that setup pane. Each question has a suggested answer filled in: accept each one with enter until the pane says it saved widgets/demo/widget.json. Go back to the claude pane and run /widget: demo is listed. Run /widget open demo, view its pane: it shows a panel for demo with no Python traceback.

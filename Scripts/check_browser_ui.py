"""Exercise the desktop widgets in a hidden window; no server access."""
import tkinter as tk
from browser import Browser,Collection

window=tk.Tk()
window.withdraw()
app=Browser(window,Collection())
try:
    window.update_idletasks()
    assert len(app.tree.get_children())==320
    app.availability.set('Genome available')
    app.refresh()
    assert len(app.tree.get_children())==211
    sid=app.tree.get_children()[0]
    app.tree.selection_set(sid)
    app.select()
    assert not app.copy_button.instate(['disabled'])
    assert 'Genome file:' in app.details.get('1.0','end')
    app.availability.set('Raw reads only')
    app.refresh()
    assert len(app.tree.get_children())==109
    app.tree.selection_set(app.tree.get_children()[0])
    app.select()
    assert app.copy_button.instate(['disabled'])
    assert 'No assembled genome' in app.details.get('1.0','end')
    app.search.set('no-such-isolate-123456789')
    app.refresh()
    assert not app.tree.get_children()
    app.reset()
    assert len(app.tree.get_children())==320
    print('Desktop widget checks passed: filters, selection, details, action states, reset.')
finally:
    app.close()

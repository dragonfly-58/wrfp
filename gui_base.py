# gui_base.py
import tkinter as tk
from tkinter import ttk
from app_styles import (
    GUI_COLORS, GUI_FONTS, GUI_SPACING, GUI_DIMENSIONS,
    apply_button_style, apply_frame_style, apply_label_style,
    apply_entry_style, apply_listbox_style, setup_gui_styles
)

class BaseForm(tk.Toplevel):
    """Base class for all forms with consistent styling."""
    
    def __init__(self, parent, title="Form"):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=GUI_COLORS['bg_main'])
        
        # Initialize styles
        setup_gui_styles()
        
    def create_header(self, text):
        """Create a styled header frame."""
        header_frame = tk.Frame(self)
        apply_frame_style(header_frame, 'header')
        header_frame.pack(fill='x', padx=0, pady=0)
        
        header_label = tk.Label(header_frame, text=text)
        apply_label_style(header_label, 'header')
        header_label.pack(pady=GUI_SPACING['medium'])
        
        return header_frame
    
    def create_content_frame(self):
        """Create a styled content frame."""
        content_frame = tk.Frame(self)
        apply_frame_style(content_frame, 'content')
        content_frame.pack(fill='both', expand=True, 
                          padx=GUI_SPACING['large'], 
                          pady=GUI_SPACING['large'])
        return content_frame
    
    def create_button_frame(self):
        """Create a styled button frame."""
        button_frame = tk.Frame(self)
        apply_frame_style(button_frame, 'main')
        button_frame.pack(fill='x', padx=GUI_SPACING['large'], 
                         pady=GUI_SPACING['medium'])
        return button_frame
    
    def create_label(self, parent, text, style='normal'):
        """Create a styled label."""
        label = tk.Label(parent, text=text)
        apply_label_style(label, style)
        return label
    
    def create_entry(self, parent, width=None):
        """Create a styled entry widget."""
        entry = tk.Entry(parent, width=width or GUI_DIMENSIONS['input_width'])
        apply_entry_style(entry)
        return entry
    
    def create_button(self, parent, text, command, style='primary'):
        """Create a styled button."""
        button = tk.Button(parent, text=text, command=command)
        apply_button_style(button, style)
        return button
    
    def create_labeled_entry(self, parent, label_text, row):
        """Create a label and entry pair in a grid layout."""
        label = self.create_label(parent, label_text, 'normal')
        label.grid(row=row, column=0, sticky='e', 
                   padx=GUI_SPACING['small'], 
                   pady=GUI_SPACING['small'])
        
        entry = self.create_entry(parent)
        entry.grid(row=row, column=1, sticky='w', 
                   padx=GUI_SPACING['small'], 
                   pady=GUI_SPACING['small'])
        
        return label, entry


class BaseDashboard(tk.Frame):
    """Base class for dashboards with consistent styling."""
    
    def __init__(self, parent):
        super().__init__(parent)
        apply_frame_style(self, 'main')
        setup_gui_styles()
    
    def create_section(self, title):
        """Create a styled section with title."""
        section_frame = tk.LabelFrame(self, text=title,
                                      font=GUI_FONTS['subheader'],
                                      bg=GUI_COLORS['bg_frame'],
                                      fg=GUI_COLORS['text_primary'],
                                      relief='solid',
                                      bd=1)
        return section_frame


class AutocompleteCombobox(ttk.Combobox):
    def __init__(self, master=None, autocomplete_list=None, **kwargs):
        super().__init__(master, **kwargs)

        self.autocomplete_list = autocomplete_list or []

        # Ensure we have a textvariable
        var = self.cget("textvariable")
        if not var:
            self.var = tk.StringVar()
            self.config(textvariable=self.var)
        else:
            self.var = var

        self["values"] = self.autocomplete_list

        # Bind typing
        self.bind("<KeyRelease>", self.on_keyrelease)
        self.bind("<Down>", self.open_dropdown)
        self.bind("<Return>", self.confirm_selection)

    def on_keyrelease(self, event):
        # ignore navigation keys
        if event.keysym in ("Up", "Down", "Escape", "Return"):
            return

        typed = self.var.get()

        if typed == "":
            self["values"] = self.autocomplete_list
            self.after_idle(self.open_dropdown)
            return

        # Filter matches
        matches = [
            item for item in self.autocomplete_list
            if typed.lower() in item.lower()
        ]

        self["values"] = matches

        # Keep what user typed, allow spaces
        self.var.set(typed)
        self.selection_clear()      # ← FIX: allows space typing
        self.icursor(len(typed))

        if matches:
            self.after_idle(self.open_dropdown)

    def open_dropdown(self, event=None):
        try:
            self.tk.call(self._w, "dropdown", "show")
        except tk.TclError:
            pass

    def confirm_selection(self, event=None):
        try:
            current = self.get()
            self.var.set(current)
        except:
            pass
        self.event_generate("<Escape>")

# forms.py
"""
Form classes for Woods Run Forest Products application.
All forms use the BaseForm class for consistent styling.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from gui_base import BaseForm
from gui_base import AutocompleteCombobox
from app_styles import (
    GUI_SPACING, 
    GUI_COLORS, 
    GUI_FONTS,
    apply_frame_style,
    apply_label_style,
    apply_entry_style,
    apply_button_style,
    setup_gui_styles
)
from tkcalendar import DateEntry
from datetime import datetime

class AddLoggerForm(BaseForm):
    """Form for adding a new logger."""
    
    def __init__(self, parent, execute_query_func):
        super().__init__(parent, "Add Logger")
        self.execute_query = execute_query_func
        
        # Create header
        self.create_header("Add New Logger")
        
        # Create content frame
        content = self.create_content_frame()
        
        # Define form fields
        fields = [
            ("Logger Name:", "name", True),
            ("Address:", "address", False),
            ("City:", "city", False),
            ("State:", "state", False),
            ("Zip:", "zip", False),
            ("Phone:", "phone", False)
        ]
        
        # Create entries dictionary
        self.entries = {}
        
        # Create form fields
        for idx, (label, key, required) in enumerate(fields):
            display_label = f"{label} *" if required else label
            
            field_label = self.create_label(content, display_label, 'normal')
            field_label.grid(row=idx, column=0, sticky='e',
                           padx=GUI_SPACING['medium'],
                           pady=GUI_SPACING['small'])
            
            entry = self.create_entry(content, width=30)
            entry.grid(row=idx, column=1, sticky='w',
                      padx=GUI_SPACING['medium'],
                      pady=GUI_SPACING['small'])
            
            self.entries[key] = entry
        
        # Set focus to first field
        self.entries['name'].focus()
        
        # Create button frame
        button_frame = self.create_button_frame()
        
        # Add buttons
        self.create_button(button_frame, "Save", self.save_logger, 'primary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Clear", self.clear_fields, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Close", self.destroy, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
        
        # Center the window
        self.center_window()
    
    def center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'+{x}+{y}')
    
    def clear_fields(self):
        """Clear all entry fields."""
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        self.entries['name'].focus()
    
    def save_logger(self):
        """Save logger to database."""
        name = self.entries['name'].get().strip()
        
        if not name:
            messagebox.showwarning("Input Error", 
                                 "Logger Name is required!", 
                                 parent=self)
            self.entries['name'].focus()
            return
        
        # Collect all field values
        values = (
            name,
            self.entries['address'].get().strip(),
            self.entries['city'].get().strip(),
            self.entries['state'].get().strip(),
            self.entries['zip'].get().strip(),
            self.entries['phone'].get().strip()
        )
        
        try:
            affected = self.execute_query(
                """INSERT INTO loggers (LoggerName, LoggerAddress, LoggerCity, 
                                        LoggerState, LoggerZip, Phone) 
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                values,
                fetch=False
            )
            
            if affected:
                messagebox.showinfo("Success", 
                                  f"Logger '{name}' added successfully!", 
                                  parent=self)
                # Clear all fields
                self.clear_fields()
        except Exception as e:
            messagebox.showerror("Database Error",
                               f"Error adding logger: {str(e)}",
                               parent=self)

class ViewSlipRecordsWindow(tk.Toplevel):
    """Window for viewing and managing scale slip records."""

    def load_species(self):
        """Load species list from database."""
        from claude_test import load_species
        return load_species()

    def load_logtypes(self):
        """Load log types from database."""
        from claude_test import load_logtypes
        return load_logtypes()

    def load_length(self):
        """Load lengths from database."""
        from claude_test import load_length
        return load_length()

    def load_size(self):
        """Load sizes from database."""
        from claude_test import load_size
        return load_size()

    def load_contracts(self):
        """Load contract types from database."""
        from claude_test import load_contracts
        return load_contracts()

    def __init__(self, parent, fetch_all_func, execute_query_func, load_loggers_func):
        super().__init__(parent)
        self.title("Scale Slip Records")
        self.geometry("1400x650")
        self.configure(bg=GUI_COLORS['bg_main'])
        
        # Store function references
        self.fetch_all_scale_slips = fetch_all_func
        self.execute_query = execute_query_func
        self.load_loggers = load_loggers_func
        
        # Setup styles
        setup_gui_styles()
        
        # Fetch data
        self.headers, self.data, self.display_headers = self.fetch_all_scale_slips()
        
        if not self.data:
            messagebox.showinfo("No Data", "No scale slip records found.")
            self.destroy()
            return
        
        self.build_ui()

    def build_ui(self):
        """Build the UI components."""
        # Header
        header_frame = tk.Frame(self)
        apply_frame_style(header_frame, 'header')
        header_frame.pack(fill='x', padx=0, pady=0)
        
        header_label = tk.Label(header_frame, text="Scale Slip Records")
        apply_label_style(header_label, 'header')
        header_label.pack(pady=GUI_SPACING['medium'])
        
        # Search frame
        search_frame = tk.Frame(self)
        apply_frame_style(search_frame, 'content')
        search_frame.pack(fill='x', padx=GUI_SPACING['large'], pady=GUI_SPACING['small'])
        
        search_label = tk.Label(search_frame, text="Search:")
        apply_label_style(search_label, 'standard')
        search_label.pack(side='left', padx=(0, GUI_SPACING['small']))
        
        # Add hint text
        hint_label = tk.Label(search_frame, text="(by Logger Name or Slip #)")
        apply_label_style(hint_label, 'standard')
        hint_label.pack(side='left', padx=(0, GUI_SPACING['small']))
        
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.on_search())
        
        search_entry = tk.Entry(search_frame, textvariable=self.search_var)
        apply_entry_style(search_entry)
        search_entry.pack(side='left', padx=GUI_SPACING['small'])
        
        clear_btn = tk.Button(search_frame, text="Clear", command=self.clear_search)
        apply_button_style(clear_btn, 'secondary')
        clear_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        # Table frame
        table_frame = tk.Frame(self)
        apply_frame_style(table_frame, 'content')
        table_frame.pack(fill='both', expand=True, 
                        padx=GUI_SPACING['large'], pady=GUI_SPACING['large'])
        
        # Create Treeview FIRST
        self.tree = ttk.Treeview(table_frame, columns=self.display_headers, 
                                show='headings', height=20)
        
        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        # Grid layout
        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Store indices
        self.scale_slip_id_index = self.headers.index('ScaleSlip_ID')
        self.logger_name_index = self.display_headers.index('LoggerName')
        self.slip_number_index = self.display_headers.index('Scale_Slip_Number')
        
        # NOW setup columns with custom headings, widths, and alignments
        column_config = {
            'LoggerName': ('Logger Name', 180, 'w'),
            'Scale_Slip_Number': ('Slip #', 100, 'center'),
            'Scale_Date': ('Date', 100, 'center'),
            'Week_Code': ('Week', 80, 'center'),
            'Size': ('Size', 80, 'center'),
            'Species': ('Species', 100, 'center'),
            'Cords': ('Cords', 80, 'w'),
            'Price': ('Price', 80, 'e'),
            'Type': ('Type', 100, 'w'),
            'Length': ('Length', 80, 'center'),
            'Comments': ('Comments', 150, 'w'),
            'Contract_Type': ('Contract', 120, 'w'),
        }

        for col in self.display_headers:
            # Get custom config or use defaults
            if col in column_config:
                heading, width, anchor = column_config[col]
            else:
                heading, width, anchor = col, 100, 'center'
            
            self.tree.heading(col, text=heading, 
                            command=lambda c=col: self.treeview_sort_column(c, False))
            self.tree.column(col, width=width, anchor=anchor)
        
        # Initial population
        self.populate_tree()
        
        # Button frame
        button_frame = tk.Frame(self)
        apply_frame_style(button_frame, 'main')
        button_frame.pack(fill='x', padx=GUI_SPACING['large'], pady=GUI_SPACING['medium'])
        
        edit_btn = tk.Button(button_frame, text="Edit Selected", command=self.edit_selected)
        apply_button_style(edit_btn, 'primary')
        edit_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        delete_btn = tk.Button(button_frame, text="Delete Selected", command=self.delete_selected)
        apply_button_style(delete_btn, 'secondary')
        delete_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        close_btn = tk.Button(button_frame, text="Close", command=self.destroy)
        apply_button_style(close_btn, 'secondary')
        close_btn.pack(side='left', padx=GUI_SPACING['small'])
        
    def populate_tree(self, filter_text=""):
        """Populate tree with filtered data."""
        self.tree.delete(*self.tree.get_children())
        
        filter_text = filter_text.lower().strip()
        
        for row in self.data:
            display_row = [row[i] for i in range(len(row)) if self.headers[i] != 'ScaleSlip_ID']
            
            # Filter logic
            if filter_text:
                logger_name = str(display_row[self.logger_name_index]).lower()
                slip_number = str(display_row[self.slip_number_index]).lower()
                
                if filter_text not in logger_name and filter_text not in slip_number:
                    continue
            
            self.tree.insert("", "end", values=display_row, tags=(row[self.scale_slip_id_index],))
    
    def on_search(self):
        """Filter table based on search text."""
        self.populate_tree(self.search_var.get())
    
    def clear_search(self):
        """Clear search field."""
        self.search_var.set("")
    
    def treeview_sort_column(self, col, reverse):
        """Sort tree contents when a column header is clicked."""
        col_index = self.display_headers.index(col)
        data_list = [(self.tree.set(k, col), k) for k in self.tree.get_children('')]
        
        try:
            data_list.sort(key=lambda t: float(t[0]) if t[0] else 0, reverse=reverse)
        except ValueError:
            data_list.sort(key=lambda t: t[0].lower() if t[0] else "", reverse=reverse)
        
        for index, (val, k) in enumerate(data_list):
            self.tree.move(k, '', index)
        
        self.tree.heading(col, command=lambda: self.treeview_sort_column(col, not reverse))
        heading_text = col + (" ▼" if reverse else " ▲")
        self.tree.heading(col, text=heading_text)
    
    def delete_selected(self):
        """Delete the selected record."""
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a record to delete.")
            return
        
        scale_slip_id = self.tree.item(selected_item[0], "tags")[0]
        
        confirm = messagebox.askyesno("Confirm Delete", 
                                     "Are you sure you want to delete this record?")
        if not confirm:
            return
        
        delete_query = "DELETE FROM log_entry WHERE ScaleSlip_ID = %s"
        result = self.execute_query(delete_query, (scale_slip_id,), fetch=False)
        
        if result:
            messagebox.showinfo("Success", "Record deleted successfully!")
            self.tree.delete(selected_item[0])
            self.data = [row for row in self.data if row[self.scale_slip_id_index] != scale_slip_id]
        else:
            messagebox.showerror("Error", "Failed to delete record.")
    
    def edit_selected(self):
        """Edit the selected record."""
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a record to edit.")
            return
        
        scale_slip_id = self.tree.item(selected_item[0], "tags")[0]
        item_values = self.tree.item(selected_item[0], "values")
 
        # Open edit form
        EditScaleSlipForm(self, self.execute_query, self.load_loggers, self.load_species, self.load_logtypes, 
                         self.load_length, self.load_size, self.load_contracts, scale_slip_id, self.display_headers, item_values,
                         self.refresh_data)

    def refresh_data(self):
        """Refresh the data after edit."""
        self.headers, self.data, self.display_headers = self.fetch_all_scale_slips()
        self.populate_tree(self.search_var.get())

class EditScaleSlipForm(BaseForm):
    """Form for editing a scale slip record."""
    
    def __init__(self, parent, execute_query_func, load_loggers_func, 
                 load_species_func, load_logtypes_func, load_length_func, load_size_func, 
                 load_contracts_func, scale_slip_id, display_headers, item_values, refresh_callback):
        super().__init__(parent, "Edit Scale Slip")
        self.geometry("600x850")
        
        self.execute_query = execute_query_func
        self.load_loggers = load_loggers_func
        self.load_species = load_species_func
        self.load_logtypes = load_logtypes_func
        self.load_length = load_length_func
        self.load_size = load_size_func
        self.load_contracts = load_contracts_func
        self.scale_slip_id = scale_slip_id
        self.display_headers = display_headers
        self.item_values = item_values
        self.refresh_callback = refresh_callback
        
        # Load dropdown data
        self.logger_ids, self.logger_names = self.load_loggers()
        self.species_list = self.load_species()
        self.logtype_list = self.load_logtypes()
        self.length_list = self.load_length()
        self.size_list = self.load_size()
        self.contract_ids, self.contract_types = self.load_contracts()

        # Create header
        self.create_header("Edit Scale Slip")
        
        # Create content frame
        content = self.create_content_frame()
        
        # Build form
        self.build_form(content)
        
        # Center window
        self.center_window()
    
    def build_form(self, content):
        """Build the edit form."""
        self.entry_widgets = {}
        row = 0
        
        for i, header in enumerate(self.display_headers):
            if header == "Contract_Type":
                continue
            
            # Format label text
            label_text = header.replace('_', ' ')
            if label_text == "Loggername":
                label_text = "Logger"
            elif label_text == "Scale Slip Number":
                label_text = "Scale Slip Number"
            elif label_text == "Scale Date":
                label_text = "Date"
            
            # Create label
            self.create_label(content, label_text + ":", 'normal').grid(
                row=row, column=0, sticky='e', 
                padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
            
            # Special handling for different field types
            if header == "LoggerName":
                combo = AutocompleteCombobox(content, 
                                            autocomplete_list=self.logger_names,
                                            width=30)
                combo.set(self.item_values[i] if self.item_values[i] else "")
                combo.grid(row=row, column=1, sticky='w', 
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                # Store: combo, its var, logger_ids, logger_names
                self.entry_widgets[header] = (combo, combo.var, self.logger_ids, self.logger_names)
                
            elif header == "Scale_Date":
                date_value = self.item_values[i]
                
                if date_value and date_value != "None":
                    try:
                        for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d']:
                            try:
                                date_obj = datetime.strptime(date_value, fmt)
                                break
                            except ValueError:
                                continue
                        else:
                            date_obj = datetime.now()
                    except Exception:
                        date_obj = datetime.now()
                else:
                    date_obj = datetime.now()
                
                date_entry = DateEntry(content, width=15,
                                      background=GUI_COLORS['bg_button'],
                                      foreground='white', 
                                      borderwidth=2,
                                      date_pattern='mm-dd-yyyy')
                date_entry.set_date(date_obj.date())
                date_entry.grid(row=row, column=1, sticky='w', 
                               padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = date_entry

            elif header == "Species":
                combo = ttk.Combobox(content, values=self.species_list, width=15)
                combo.set(self.item_values[i] if self.item_values[i] else "")
                combo.grid(row=row, column=1, sticky='w', 
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = combo

            elif header == "Type":
                combo = ttk.Combobox(content, values=self.logtype_list, width=15)
                combo.set(self.item_values[i] if self.item_values[i] else "")
                combo.grid(row=row, column=1, sticky='w', 
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = combo

            elif header == "Size":
                combo = ttk.Combobox(content, values=self.size_list, width=15)
                combo.set(self.item_values[i] if self.item_values[i] else "")
                combo.grid(row=row, column=1, sticky='w', 
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = combo

            elif header == "Length":
                combo = ttk.Combobox(content, values=self.length_list, width=15)
                combo.set(self.item_values[i] if self.item_values[i] else "")
                combo.grid(row=row, column=1, sticky='w', 
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = combo
            
            elif header == "Contract":
                combo = ttk.Combobox(content, values=self.contract_types, width=15)
                combo.set(self.item_values[i] if self.item_values[i] else "")
                combo.grid(row=row, column=1, sticky='w', 
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = (combo, self.contract_ids, self.contract_types)
                
            elif header == "Comments":
                # Text widget for comments
                comments_text = tk.Text(content, width=25, height=4,
                                       font=GUI_FONTS['input'],
                                       bg=GUI_COLORS['bg_input'],
                                       fg=GUI_COLORS['text_primary'],
                                       relief='solid', bd=1)
                comments_text.insert("1.0", self.item_values[i] if self.item_values[i] else "")
                comments_text.grid(row=row, column=1, sticky='w', 
                                  padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = comments_text
                
            else:
                # Regular entry field
                entry = self.create_entry(content, width=15)
                value = str(self.item_values[i]) if self.item_values[i] else ""
                entry.insert(0, value)
                entry.grid(row=row, column=1, sticky='w', 
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
                self.entry_widgets[header] = entry
            
            row += 1
        
        # Create button frame
        button_frame = self.create_button_frame()
        
        self.create_button(button_frame, "Save Changes", self.save_changes, 'primary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Cancel", self.destroy, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])    

    def center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'+{x}+{y}')
    
    def save_changes(self):
        """Save the edited data to the database."""
        try:
            update_fields = []
            params = []
            
            for header in self.display_headers:
                if header == "Contract_Type":
                    continue
                
                widget = self.entry_widgets.get(header)
                if not widget:
                    continue
                
                if header == "LoggerName":
                    combo, logger_var, logger_ids, logger_names = widget
                    selected_name = logger_var.get()
                    try:
                        logger_idx = logger_names.index(selected_name)
                        logger_id = logger_ids[logger_idx]
                        update_fields.append("Logger_ID = %s")
                        params.append(logger_id)
                    except (ValueError, IndexError):
                        messagebox.showerror("Error", "Invalid logger selection.", parent=self)
                        return
                        
                elif header == "Scale_Date":
                    value = widget.get_date().strftime('%Y-%m-%d')
                    update_fields.append(f"{header} = %s")
                    params.append(value)
                
                elif header == "Comments":
                    value = widget.get("1.0", "end-1c").strip()
                    update_fields.append(f"{header} = %s")
                    params.append(value)

                elif header == "Contract":
                    combo, contract_ids, contract_types = widget
                    selected_contract = combo.get()
                    try:
                        if selected_contract and selected_contract != "None":
                            contract_idx = contract_types.index(selected_contract)
                            contract_id = contract_ids[contract_idx]
                            update_fields.append("Contract_ID = %s")
                            params.append(contract_id)
                        else:
                            update_fields.append("Contract_ID = %s")
                            params.append(None)
                    except (ValueError, IndexError):
                        update_fields.append("Contract_ID = %s")
                        params.append(None)
                    
                else:
                    value = widget.get().strip()
                    
                    # Handle numeric fields
                    if header in ["Cords", "Price"]:
                        value = float(value) if value else None
                    elif header == "Week_Code":
                        value = int(value) if value else None
                    
                    update_fields.append(f"{header} = %s")
                    params.append(value)


                    
            # Add the WHERE clause parameter
            params.append(self.scale_slip_id)
            
            # Execute update
            update_query = f"UPDATE log_entry SET {', '.join(update_fields)} WHERE ScaleSlip_ID = %s"
            result = self.execute_query(update_query, tuple(params), fetch=False)
            
            if result:
                messagebox.showinfo("Success", "Record updated successfully!", parent=self)
                self.refresh_callback()
                self.destroy()
            else:
                messagebox.showerror("Error", "Failed to update record.", parent=self)
                
        except ValueError as ve:
            messagebox.showerror("Error", f"Invalid number format: {str(ve)}", parent=self)
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}", parent=self)

class EditLoggerForm(BaseForm):
    """Form for editing an existing logger."""
    
    def __init__(self, parent, execute_query_func, logger_data):
        super().__init__(parent, "Edit Logger")
        self.execute_query = execute_query_func
        self.logger_id = logger_data[0]  # Assuming first element is ID
        
        # Create header
        self.create_header("Edit Logger")
        
        # Create content frame
        content = self.create_content_frame()
        
        # Define form fields
        fields = [
            ("Logger Name:", "name", True, logger_data[1]),
            ("Address:", "address", False, logger_data[2] if len(logger_data) > 2 else ""),
            ("City:", "city", False, logger_data[3] if len(logger_data) > 3 else ""),
            ("State:", "state", False, logger_data[4] if len(logger_data) > 4 else ""),
            ("Zip:", "zip", False, logger_data[5] if len(logger_data) > 5 else ""),
            ("Phone:", "phone", False, logger_data[6] if len(logger_data) > 6 else "")
        ]
        
        # Create entries dictionary
        self.entries = {}
        
        # Create form fields with existing data
        for idx, (label, key, required, value) in enumerate(fields):
            display_label = f"{label} *" if required else label
            
            field_label = self.create_label(content, display_label, 'normal')
            field_label.grid(row=idx, column=0, sticky='e',
                           padx=GUI_SPACING['medium'],
                           pady=GUI_SPACING['small'])
            
            entry = self.create_entry(content, width=30)
            entry.grid(row=idx, column=1, sticky='w',
                      padx=GUI_SPACING['medium'],
                      pady=GUI_SPACING['small'])
            entry.insert(0, value or "")
            
            self.entries[key] = entry
        
        # Set focus to first field
        self.entries['name'].focus()
        
        # Create button frame
        button_frame = self.create_button_frame()
        
        # Add buttons
        self.create_button(button_frame, "Update", self.update_logger, 'primary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Cancel", self.destroy, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
        
        # Center the window
        self.center_window()
    
    def center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'+{x}+{y}')
    
    def update_logger(self):
        """Update logger in database."""
        name = self.entries['name'].get().strip()
        
        if not name:
            messagebox.showwarning("Input Error", 
                                 "Logger Name is required!", 
                                 parent=self)
            self.entries['name'].focus()
            return
        
        # Collect all field values
        values = (
            name,
            self.entries['address'].get().strip(),
            self.entries['city'].get().strip(),
            self.entries['state'].get().strip(),
            self.entries['zip'].get().strip(),
            self.entries['phone'].get().strip(),
            self.logger_id
        )
        
        try:
            affected = self.execute_query(
                """UPDATE loggers 
                   SET LoggerName=%s, LoggerAddress=%s, LoggerCity=%s,
                       LoggerState=%s, LoggerZip=%s, Phone=%s
                   WHERE Logger_ID=%s""",
                values,
                fetch=False
            )
            
            if affected:
                messagebox.showinfo("Success", 
                                  f"Logger '{name}' updated successfully!", 
                                  parent=self)
                self.destroy()
        except Exception as e:
            messagebox.showerror("Database Error",
                               f"Error updating logger: {str(e)}",
                               parent=self)

class ViewLoggersWindow(tk.Toplevel):
    """Window for viewing and managing logger records."""
    
    def __init__(self, parent, execute_query_func):
        super().__init__(parent)
        self.title("Loggers")
        self.geometry("900x500")
        self.configure(bg=GUI_COLORS['bg_main'])
        
        # Store function reference
        self.execute_query = execute_query_func
        
        # Setup styles
        setup_gui_styles()
        
        self.build_ui()
        self.load_logger_data()
    
    def build_ui(self):
        """Build the UI components."""
        # Header
        header_frame = tk.Frame(self)
        apply_frame_style(header_frame, 'header')
        header_frame.pack(fill='x', padx=0, pady=0)
        
        header_label = tk.Label(header_frame, text="Logger Records")
        apply_label_style(header_label, 'header')
        header_label.pack(pady=GUI_SPACING['medium'])
        
        # Table frame
        table_frame = tk.Frame(self)
        apply_frame_style(table_frame, 'content')
        table_frame.pack(fill='both', expand=True, 
                        padx=GUI_SPACING['large'], pady=GUI_SPACING['large'])
        
        # Create Treeview
        self.tree = ttk.Treeview(
            table_frame,
            columns=("Logger_ID", "Name", "Address", "City", "State", "Zip", "Phone"),
            show='headings',
            height=15
        )
        
        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        # Grid layout
        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Configure columns
        columns_config = {
            "Logger_ID": ("ID", 20, 'center'),
            "Name": ("Name", 200, 'w'),
            "Address": ("Address", 150, 'w'),
            "City": ("City", 120, 'w'),
            "State": ("State", 40, 'center'),
            "Zip": ("Zip", 40, 'center'),
            "Phone": ("Phone", 160, 'w')
        }
        
        for col, (heading, width, anchor) in columns_config.items():
            self.tree.heading(col, text=heading, 
                            command=lambda c=col: self.treeview_sort_column(c, False))
            self.tree.column(col, width=width, anchor=anchor)
        
        # Button frame
        button_frame = tk.Frame(self)
        apply_frame_style(button_frame, 'main')
        button_frame.pack(fill='x', padx=GUI_SPACING['large'], pady=GUI_SPACING['medium'])
        
        edit_btn = tk.Button(button_frame, text="Edit Selected", command=self.edit_selected)
        apply_button_style(edit_btn, 'primary')
        edit_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        delete_btn = tk.Button(button_frame, text="Delete Selected", command=self.delete_selected)
        apply_button_style(delete_btn, 'secondary')
        delete_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        refresh_btn = tk.Button(button_frame, text="Refresh", command=self.load_logger_data)
        apply_button_style(refresh_btn, 'secondary')
        refresh_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        close_btn = tk.Button(button_frame, text="Close", command=self.destroy)
        apply_button_style(close_btn, 'secondary')
        close_btn.pack(side='left', padx=GUI_SPACING['small'])
    
    def load_logger_data(self):
        """Load logger records into treeview."""
        # Clear existing items
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        # Fetch data
        headers, rows = self.execute_query(
            """SELECT Logger_ID, LoggerName, LoggerAddress, LoggerCity, 
                      LoggerState, LoggerZip, Phone 
               FROM loggers 
               ORDER BY LoggerName"""
        )
        
        # Populate tree
        for row in rows:
            self.tree.insert("", "end", values=row)
        
        if not rows:
            messagebox.showinfo("Info", "No logger records found.", parent=self)
    
    def treeview_sort_column(self, col, reverse):
        """Sort tree contents when a column header is clicked."""
        data_list = [(self.tree.set(k, col), k) for k in self.tree.get_children('')]
        
        try:
            data_list.sort(key=lambda t: float(t[0]) if t[0] else 0, reverse=reverse)
        except ValueError:
            data_list.sort(key=lambda t: t[0].lower() if t[0] else "", reverse=reverse)
        
        for index, (val, k) in enumerate(data_list):
            self.tree.move(k, '', index)
        
        self.tree.heading(col, command=lambda: self.treeview_sort_column(col, not reverse))
        heading_text = col + (" ▼" if reverse else " ▲")
        self.tree.heading(col, text=heading_text)
    
    def edit_selected(self):
        """Edit selected logger record."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", 
                                 "Please select a record to edit.", 
                                 parent=self)
            return
        
        item = self.tree.item(selected[0])
        logger_data = item["values"]
        
        # Open edit form
        edit_form = EditLoggerForm(self, self.execute_query, logger_data)
        self.wait_window(edit_form)
        
        # Refresh after edit
        self.load_logger_data()
    
    def delete_selected(self):
        """Delete selected logger record."""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", 
                                 "Please select a record to delete.", 
                                 parent=self)
            return
        
        item = self.tree.item(selected[0])
        record_id = item["values"][0]
        logger_name = item["values"][1]
        
        if not messagebox.askyesno("Confirm Delete", 
                                  f"Delete logger '{logger_name}' permanently?\n\n"
                                  "Warning: This cannot be undone!", 
                                  parent=self):
            return
        
        try:
            affected = self.execute_query(
                "DELETE FROM loggers WHERE Logger_ID = %s",
                (record_id,),
                fetch=False
            )
            
            if affected:
                self.tree.delete(selected[0])
                messagebox.showinfo("Success", 
                                  f"Logger '{logger_name}' deleted successfully.", 
                                  parent=self)
        except Exception as e:
            messagebox.showerror("Error", 
                               f"Failed to delete logger: {str(e)}", 
                               parent=self)

class EnterContractInfoForm(BaseForm):
    """Form for entering contract information."""
    
    def __init__(self, parent, execute_query_func, load_loggers_func, load_contracts_func,
                 load_species_func, load_logtypes_func, load_length_func, load_size_func,
                 validate_slip_number_func, validate_numeric_field_func,
                 contract_none_option, prefill_contract=None, prefill_slip=None):
        super().__init__(parent, "Enter Contract Information")
        
        self.geometry("600x850")
        
        # Store function references
        self.execute_query = execute_query_func
        self.load_loggers = load_loggers_func
        self.load_contracts = load_contracts_func
        self.load_species = load_species_func
        self.load_logtypes = load_logtypes_func
        self.load_length = load_length_func
        self.load_size = load_size_func
        self.validate_slip_number = validate_slip_number_func
        self.validate_numeric_field = validate_numeric_field_func
        self.CONTRACT_NONE_OPTION = contract_none_option
        
        # Load dropdown data
        self.logger_ids, self.logger_names = self.load_loggers()
        self.contract_ids, self.contract_types = self.load_contracts()
        self.species_list = self.load_species()
        self.logtype_list = self.load_logtypes()
        self.length_list = self.load_length()
        self.size_list = self.load_size()
        
        # Create header
        self.create_header("Enter Contract Information")
        
        # Create content frame
        content = self.create_content_frame()
        
        # Variables
        self.logger_var = tk.StringVar()
        self.slip_var = tk.StringVar(value=prefill_slip or "")
        self.size_var = tk.StringVar()
        self.species_var = tk.StringVar()
        self.cords_var = tk.StringVar()
        self.flatfee_var = tk.StringVar()
        self.price_var = tk.StringVar()
        self.type_var = tk.StringVar()
        self.length_var = tk.StringVar()
        self.cost_var = tk.StringVar(value="0.00")
        self.contract_var = tk.StringVar()
        
        # Bind cost calculation
        self.cords_var.trace_add("write", self.update_cost)
        self.price_var.trace_add("write", self.update_cost)
        
        # Build form
        self.build_form(content, prefill_contract)
        
        # Center window
        self.center_window()
    
    def build_form(self, content, prefill_contract):
        """Build the form layout."""
        row = 0
        
        # Logger
        self.create_label(content, "Contractor:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.combo_logger = ttk.Combobox(content, textvariable=self.logger_var,
                                        values=self.logger_names, width=30)
        self.combo_logger.grid(row=row, column=1, sticky='w',
                              padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.combo_logger.focus()
        row += 1
        
        # Contract Type
        self.create_label(content, "Contract Type:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.combo_contract = ttk.Combobox(content, textvariable=self.contract_var,
                                          values=self.contract_types, width=15)
        self.combo_contract.grid(row=row, column=1, sticky='w',
                                padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        # Prefill contract if provided
        if prefill_contract:
            self.after(10, lambda: self.combo_contract.set(prefill_contract))
        row += 1
        
        # Contract help
        help_label = tk.Label(content, text="Select the contract type.",
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.grid(row=row, column=1, sticky='w', padx=GUI_SPACING['medium'])
        row += 1
        
        # Scale Slip Number
        self.create_label(content, "Scale Slip Number:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        slip_entry = self.create_entry(content, width=15)
        slip_entry.config(textvariable=self.slip_var)
        slip_entry.grid(row=row, column=1, sticky='w',
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Species
        self.create_label(content, "Species:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.species_var,
                    values=self.species_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Type
        self.create_label(content, "Type:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.type_var,
                    values=self.logtype_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Size
        self.create_label(content, "Size:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.size_var,
                    values=self.size_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Length
        self.create_label(content, "Length:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.length_var,
                    values=self.length_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Flat Fee
        self.create_label(content, "Flat Fee:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        flatfee_entry = self.create_entry(content, width=15)
        flatfee_entry.config(textvariable=self.flatfee_var)
        flatfee_entry.grid(row=row, column=1, sticky='w',
                          padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Cords
        self.create_label(content, "Cords:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        cords_entry = self.create_entry(content, width=15)
        cords_entry.config(textvariable=self.cords_var)
        cords_entry.grid(row=row, column=1, sticky='w',
                        padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Price
        self.create_label(content, "Price:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        price_entry = self.create_entry(content, width=15)
        price_entry.config(textvariable=self.price_var)
        price_entry.grid(row=row, column=1, sticky='w',
                        padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Cost (calculated)
        self.create_label(content, "Cost:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        cost_entry = self.create_entry(content, width=15)
        cost_entry.config(textvariable=self.cost_var, state='readonly')
        cost_entry.grid(row=row, column=1, sticky='w',
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Comments
        self.create_label(content, "Comments:", 'normal').grid(
            row=row, column=0, sticky='ne', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.comments_text = tk.Text(content, width=25, height=4,
                                     font=GUI_FONTS['input'],
                                     bg=GUI_COLORS['bg_input'],
                                     fg=GUI_COLORS['text_primary'],
                                     relief='solid', bd=1)
        self.comments_text.grid(row=row, column=1, sticky='w',
                               padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Create button frame
        button_frame = self.create_button_frame()
        
        # Buttons
        self.create_button(button_frame, "Save Record", self.save_record, 'primary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Cancel", self.destroy, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
    
    def center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'+{x}+{y}')
    
    def update_cost(self, *args):
        """Update cost calculation when cords or price changes."""
        try:
            cords_val = float(self.cords_var.get()) if self.cords_var.get() else 0
            price_val = float(self.price_var.get()) if self.price_var.get() else 0
            cost = cords_val * price_val
            self.cost_var.set(f"{cost:.2f}")
        except ValueError:
            self.cost_var.set("0.00")
    
    def save_record(self):
        """Save contract record to database."""
        selected_logger = self.combo_logger.get()
        if not selected_logger:
            messagebox.showwarning("Missing Logger",
                                 "Please select a logger.",
                                 parent=self)
            return
        
        slip_num = self.slip_var.get().strip()
        is_valid, error_msg = self.validate_slip_number(slip_num)
        if not is_valid:
            messagebox.showerror("Validation Error", error_msg, parent=self)
            return
        
        # Validate numeric fields
        flatfee_val, error = self.validate_numeric_field(self.flatfee_var.get(), "Flat Fee")
        if error:
            messagebox.showerror("Validation Error", error, parent=self)
            return
        
        cords_val, error = self.validate_numeric_field(self.cords_var.get(), "Cords")
        if error:
            messagebox.showerror("Validation Error", error, parent=self)
            return
        
        price_val, error = self.validate_numeric_field(self.price_var.get(), "Price")
        if error:
            messagebox.showerror("Validation Error", error, parent=self)
            return
        
        # Get logger ID
        try:
            index = self.logger_names.index(selected_logger)
            logger_id = self.logger_ids[index]
        except ValueError:
            messagebox.showerror("Error", "Selected logger not found.", parent=self)
            return
        
        # Get contract ID
        selected_contract = self.combo_contract.get()
        contract_id = None
        if selected_contract and selected_contract != self.CONTRACT_NONE_OPTION:
            try:
                contract_index = self.contract_types.index(selected_contract)
                contract_id = self.contract_ids[contract_index]
            except ValueError:
                pass
        
        # Collect form data
        values = (
            logger_id,
            contract_id,
            slip_num,
            flatfee_val,
            self.size_var.get().strip(),
            self.species_var.get().strip(),
            cords_val,
            price_val,
            self.type_var.get().strip(),
            self.length_var.get().strip(),
            self.comments_text.get("1.0", "end-1c").strip()
        )
        
        try:
            affected = self.execute_query(
                """INSERT INTO contracted 
                   (Logger_ID, Contract_ID, ScaleSlip, Flat_Fee, Size, Species, 
                    Cords, Price, Type, Length, Comments)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                values,
                fetch=False
            )
            
            if affected:
                messagebox.showinfo("Success",
                                  "Contract record saved successfully!",
                                  parent=self)
                self.destroy()
        except Exception as e:
            messagebox.showerror("Database Error",
                               f"Error saving contract record: {str(e)}",
                               parent=self)

class AddContractorForm(BaseForm):
    """Form for adding a new contractor."""
    
    def __init__(self, parent, execute_query_func):
        super().__init__(parent, "Add Contractor")
        self.execute_query = execute_query_func
        
        # Create header
        self.create_header("Add New Contractor")
        
        # Create content frame
        content = self.create_content_frame()
        
        # Define form fields
        fields = [
            ("Contractor Name:", "name", True),
            ("Contract Type:", "contract_type", False),
            ("Rate:", "rate", False),
        ]
        
        # Create entries dictionary
        self.entries = {}
        
        # Create form fields
        for idx, (label, key, required) in enumerate(fields):
            display_label = f"{label} *" if required else label
            
            field_label = self.create_label(content, display_label, 'normal')
            field_label.grid(row=idx, column=0, sticky='e',
                           padx=GUI_SPACING['medium'],
                           pady=GUI_SPACING['small'])
            
            entry = self.create_entry(content, width=30)
            entry.grid(row=idx, column=1, sticky='w',
                      padx=GUI_SPACING['medium'],
                      pady=GUI_SPACING['small'])
            
            self.entries[key] = entry
        
        # Set focus to first field
        self.entries['name'].focus()
        
        # Create button frame
        button_frame = self.create_button_frame()
        
        # Add buttons
        self.create_button(button_frame, "Save", self.save_contractor, 'primary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Clear", self.clear_fields, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Close", self.destroy, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
        
        # Center the window
        self.center_window()
    
    def center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'+{x}+{y}')
    
    def clear_fields(self):
        """Clear all entry fields."""
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        self.entries['name'].focus()
    
    def save_contractor(self):
        """Save contractor to database."""
        name = self.entries['name'].get().strip()
        
        if not name:
            messagebox.showwarning("Input Error", 
                                 "Contractor Name is required!", 
                                 parent=self)
            self.entries['name'].focus()
            return
        
        # Collect all field values
        contract_type = self.entries['contract_type'].get().strip()
        rate_str = self.entries['rate'].get().strip()
        
        # Validate rate if provided
        rate = None
        if rate_str:
            try:
                rate = float(rate_str)
            except ValueError:
                messagebox.showwarning("Input Error", 
                                     "Rate must be a valid number!", 
                                     parent=self)
                self.entries['rate'].focus()
                return
        
        values = (name, contract_type, rate)
        
        try:
            affected = self.execute_query(
                """INSERT INTO contracted (Name, Contract, Rate) 
                   VALUES (%s, %s, %s)""",
                values,
                fetch=False
            )
            
            if affected:
                messagebox.showinfo("Success", 
                                  f"Contractor '{name}' added successfully!", 
                                  parent=self)
                # Clear all fields
                self.clear_fields()
        except Exception as e:
            messagebox.showerror("Database Error",
                               f"Error adding contractor: {str(e)}",
                               parent=self)

    # Add to forms.py

class AddScaleSlipForm(BaseForm):
    """Form for adding a new scale slip entry."""
    
    def __init__(self, parent, execute_query_func, load_loggers_func, load_contracts_func,
                 load_species_func, load_logtypes_func, load_length_func, load_size_func,
                 get_week_code_func, validate_slip_number_func, validate_numeric_field_func,
                 enter_contract_info_func, contract_none_option, prefill_data=None):
        super().__init__(parent, "Add Log Entry")
        
        self.geometry("600x850") 
        
        # Store function references
        self.execute_query = execute_query_func
        self.load_loggers = load_loggers_func
        self.load_contracts = load_contracts_func
        self.load_species = load_species_func
        self.load_logtypes = load_logtypes_func
        self.load_length = load_length_func
        self.load_size = load_size_func
        self.get_week_code = get_week_code_func
        self.validate_slip_number = validate_slip_number_func
        self.validate_numeric_field = validate_numeric_field_func
        self.enter_contract_info = enter_contract_info_func
        self.CONTRACT_NONE_OPTION = contract_none_option
        # Load dropdown data
        self.logger_ids, self.logger_names = self.load_loggers()
        self.contract_ids, self.contract_types = self.load_contracts()
        self.species_list = self.load_species()
        self.logtype_list = self.load_logtypes()
        self.length_list = self.load_length()
        self.size_list = self.load_size()
        
        # Create header
        self.create_header("Add New Log Entry")
        
        # Create content frame
        content = self.create_content_frame()
        
        # Variables
        self.logger_var = tk.StringVar()
        self.slip_var = tk.StringVar()
        self.size_var = tk.StringVar()
        self.species_var = tk.StringVar()
        self.cords_var = tk.StringVar()
        self.price_var = tk.StringVar()
        self.type_var = tk.StringVar()
        self.length_var = tk.StringVar()
        self.cost_var = tk.StringVar(value="0.00")
        self.contract_var = tk.StringVar()
        self.week_var = tk.StringVar()
        
        # Prefill data if provided
        if prefill_data:
            self.logger_var.set(prefill_data.get('logger', ''))
            self.slip_var.set(prefill_data.get('slip', ''))
            self.size_var.set(prefill_data.get('size', ''))
            self.species_var.set(prefill_data.get('species', ''))
            self.cords_var.set(prefill_data.get('cords', ''))
            self.price_var.set(prefill_data.get('price', ''))
            self.type_var.set(prefill_data.get('type', ''))
            self.length_var.set(prefill_data.get('length', ''))
        
        # Bind cost calculation
        self.cords_var.trace_add("write", self.update_cost)
        self.price_var.trace_add("write", self.update_cost)
        
        # Build form
        self.build_form(content, prefill_data)
        
        # Center window
        self.center_window()
    
    def build_form(self, content, prefill_data):
        """Build the form layout."""
        
        row = 0
        
        # Logger (with custom autocomplete)
        self.create_label(content, "Logger:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        self.combo_logger = AutocompleteCombobox(content, autocomplete_list=self.logger_names, width=30)
        self.combo_logger.grid(row=row, column=1, sticky='w', 
                              padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        # Update the logger_var to use the autocomplete entry
        self.logger_var = self.combo_logger.var
        
        if prefill_data:
            self.combo_logger.set(prefill_data.get('logger', ''))
        
        if not prefill_data:
            self.combo_logger.focus()
        
        row += 1

        # Scale Slip Number
        self.create_label(content, "Scale Slip Number:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        slip_entry = self.create_entry(content, width=15)
        slip_entry.config(textvariable=self.slip_var)
        slip_entry.grid(row=row, column=1, sticky='w', 
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Date
        self.create_label(content, "Date:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.date_entry = DateEntry(content, width=15,
                                    background=GUI_COLORS['bg_button'], 
                                    foreground='white',
                                    borderwidth=2, date_pattern='mm-dd-yyyy')
        self.date_entry.grid(row=row, column=1, sticky='w', 
                            padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.date_entry.bind("<<DateEntrySelected>>", lambda e: self.update_week_code())
        
        # Set initial date if prefilled
        if prefill_data and prefill_data.get('date'):
            try:
                initial_date = datetime.strptime(prefill_data['date'], '%Y-%m-%d')
                self.date_entry.set_date(initial_date)
            except:
                pass
        
        self.update_week_code()
        row += 1
        
        # Date help
        help_label = tk.Label(content, text="Click calendar or type date", 
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.grid(row=row, column=1, sticky='w', padx=GUI_SPACING['medium'])
        row += 1
        
        # Week Code (read-only)
        self.create_label(content, "Week Code:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        week_entry = self.create_entry(content, width=15)
        week_entry.config(textvariable=self.week_var, state='readonly', 
                         readonlybackground='#f0f0f0')
        week_entry.grid(row=row, column=1, sticky='w', 
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Week help
        help_label = tk.Label(content, text="Auto-calculated from date", 
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.grid(row=row, column=1, sticky='w', padx=GUI_SPACING['medium'])
        row += 1
        
        # Species
        self.create_label(content, "Species:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.species_var, 
                    values=self.species_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Type
        self.create_label(content, "Type:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.type_var, 
                    values=self.logtype_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Size
        self.create_label(content, "Size:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.size_var, 
                    values=self.size_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Cords
        self.create_label(content, "Cords:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        cords_entry = self.create_entry(content, width=15)
        cords_entry.config(textvariable=self.cords_var)
        cords_entry.grid(row=row, column=1, sticky='w', 
                        padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Length
        self.create_label(content, "Length:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        ttk.Combobox(content, textvariable=self.length_var, 
                    values=self.length_list, width=15).grid(
            row=row, column=1, sticky='w', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Price
        self.create_label(content, "Price:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        price_entry = self.create_entry(content, width=15)
        price_entry.config(textvariable=self.price_var)
        price_entry.grid(row=row, column=1, sticky='w', 
                        padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Cost (calculated)
        self.create_label(content, "Cost:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        cost_entry = self.create_entry(content, width=15)
        cost_entry.config(textvariable=self.cost_var, state="readonly")
        cost_entry.grid(row=row, column=1, sticky='w', 
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Comments
        self.create_label(content, "Comments:", 'normal').grid(
            row=row, column=0, sticky='ne', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.comments_text = tk.Text(content, width=25, height=4,
                                     font=GUI_FONTS['input'],
                                     bg=GUI_COLORS['bg_input'],
                                     fg=GUI_COLORS['text_primary'],
                                     relief='solid', bd=1)
        self.comments_text.grid(row=row, column=1, sticky='w', 
                               padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Contract
        self.create_label(content, "Contract:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.combo_contract = ttk.Combobox(content, textvariable=self.contract_var, 
                                           values=self.contract_types, width=15)
        self.combo_contract.set("")
        self.combo_contract.grid(row=row, column=1, sticky='w', 
                                padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Contract help
        help_label = tk.Label(content, justify="left",
                             text="If this scale slip is associated with a contract, choose\n"
                                  "the contract type and select Add Contract to complete", 
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.grid(row=row, column=1, sticky='w', padx=GUI_SPACING['medium'])
        row += 1
        
        # Bind contract selection
        self.contract_var.trace_add("write", self.check_contract_button)
        
        # Create button frame
        button_frame = self.create_button_frame()
        
        # Buttons
        self.create_button(button_frame, "Save Record", 
                          lambda: self.save_record(close_form=True, open_similar=False),
                          'primary').pack(side='left', padx=GUI_SPACING['small'])
        
        self.create_button(button_frame, "Save & Add Similar", 
                          lambda: self.save_record(close_form=False, open_similar=True),
                          'primary').pack(side='left', padx=GUI_SPACING['small'])
        
        self.enter_contract_btn = self.create_button(button_frame, "Add Contract", 
                                                     self.open_contract_form,
                                                     'secondary')
        self.enter_contract_btn.config(state='disabled')
        self.enter_contract_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        self.create_button(button_frame, "Cancel", self.destroy, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])


 
    def center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'+{x}+{y}')
    
    def update_cost(self, *args):
        """Update cost calculation."""
        try:
            cords_val = float(self.cords_var.get()) if self.cords_var.get() else 0
            price_val = float(self.price_var.get()) if self.price_var.get() else 0
            cost = cords_val * price_val
            self.cost_var.set(f"{cost:.2f}")
        except ValueError:
            self.cost_var.set("0.00")
    
    def update_week_code(self):
        """Calculate and update week code from date entry."""
        try:
            selected_date = self.date_entry.get_date()
            week_code = self.get_week_code(selected_date)
            self.week_var.set(week_code if week_code else "")
        except:
            self.week_var.set("")
    
    def check_contract_button(self, *args):
        """Enable/disable contract button based on selection."""
        selected = self.contract_var.get().strip()
        if selected and selected != self.CONTRACT_NONE_OPTION:
            self.enter_contract_btn.config(state="normal")
        else:
            self.enter_contract_btn.config(state="disabled")
    
    def open_contract_form(self):
        """Open contract form with prefilled data."""
        selected_contract = self.combo_contract.get() if self.combo_contract.get() else None
        slip_number = self.slip_var.get().strip()
        self.enter_contract_info(prefill_contract=selected_contract, 
                                prefill_slip=slip_number)
    
    def save_record(self, close_form=True, open_similar=False):
        """Save scale slip record to database."""
        selected_logger = self.combo_logger.get()
        if not selected_logger:
            messagebox.showwarning("Missing Logger", 
                                 "Please select a logger.", 
                                 parent=self)
            return
        
        slip_num = self.slip_var.get().strip()
        is_valid, error_msg = self.validate_slip_number(slip_num)
        if not is_valid:
            messagebox.showerror("Validation Error", error_msg, parent=self)
            return
        
        # Get date from DateEntry
        try:
            selected_date = self.date_entry.get_date()
            date_str = selected_date.strftime('%Y-%m-%d')
        except:
            messagebox.showerror("Validation Error", 
                               "Invalid date selected", 
                               parent=self)
            return
        
        week_code = self.week_var.get().strip()
        if not week_code:
            messagebox.showerror("Validation Error", 
                               "Week code could not be calculated", 
                               parent=self)
            return
        
        # Validate numeric fields
        cords_val, error = self.validate_numeric_field(self.cords_var.get(), "Cords")
        if error:
            messagebox.showerror("Validation Error", error, parent=self)
            return
        
        price_val, error = self.validate_numeric_field(self.price_var.get(), "Price")
        if error:
            messagebox.showerror("Validation Error", error, parent=self)
            return
        
        # Get logger ID
        try:
            index = self.logger_names.index(selected_logger)
            logger_id = self.logger_ids[index]
        except ValueError:
            messagebox.showerror("Error", "Selected logger not found.", parent=self)
            return
        
        # Collect form data
        values = (
            logger_id,
            slip_num,
            date_str,
            week_code,
            self.size_var.get().strip(),
            self.species_var.get().strip(),
            cords_val,
            price_val,
            self.type_var.get().strip(),
            self.length_var.get().strip(),
            self.comments_text.get("1.0", "end-1c").strip()
        )
        
        try:
            affected = self.execute_query(
                """INSERT INTO log_entry 
                   (Logger_ID, Scale_Slip_Number, Scale_Date, Week_Code, Size, 
                    Species, Cords, Price, Type, Length, Comments)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                values,
                fetch=False
            )
            
            if affected:
                messagebox.showinfo("Success", 
                                  "Record saved successfully!", 
                                  parent=self)
                
                if open_similar:
                    # Save current data for new form
                    current_data = {
                        'logger': selected_logger,
                        'slip': '',
                        'date': date_str,
                        'week': week_code,
                        'size': self.size_var.get(),
                        'species': self.species_var.get(),
                        'cords': self.cords_var.get(),
                        'price': self.price_var.get(),
                        'type': self.type_var.get(),
                        'length': self.length_var.get()
                    }
                    self.destroy()
                    # You'll need to call the parent function to create a new form
                    # This requires passing a callback or using a global function
                elif close_form:
                    self.destroy()
                else:
                    # Clear form for new entry
                    self.slip_var.set("")
                    self.date_entry.set_date(datetime.now())
                    self.update_week_code()
                    self.size_var.set("")
                    self.species_var.set("")
        except Exception as e:
            messagebox.showerror("Database Error",
                               f"Error saving record: {str(e)}",
                               parent=self)

class ViewPaidOutWindow(tk.Toplevel):
    """Window for viewing and managing paid_out records."""
    
    def __init__(self, parent, execute_query_func):
        super().__init__(parent)
        self.title("Paid Out Records")
        self.geometry("1200x700")
        self.configure(bg=GUI_COLORS['bg_main'])
        
        # Store function reference
        self.execute_query = execute_query_func

        # Initialize data to empty list
        self.data = [] 
        
        # Setup styles
        setup_gui_styles()
        
        self.build_ui()
        self.load_data()
    
    def build_ui(self):
        """Build the UI components."""
        # Header
        header_frame = tk.Frame(self)
        apply_frame_style(header_frame, 'header')
        header_frame.pack(fill='x', padx=0, pady=0)
        
        header_label = tk.Label(header_frame, text="Paid Out Records")
        apply_label_style(header_label, 'header')
        header_label.pack(pady=GUI_SPACING['medium'])
        
        # Search frame
        search_frame = tk.Frame(self)
        apply_frame_style(search_frame, 'content')
        search_frame.pack(fill='x', padx=GUI_SPACING['large'], pady=(GUI_SPACING['large'], 0))
        
        search_label = tk.Label(search_frame, text="🔍 Search:")
        apply_label_style(search_label, 'bold')
        search_label.pack(side='left', padx=(GUI_SPACING['medium'], GUI_SPACING['small']), 
                         pady=GUI_SPACING['medium'])
        
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=40)
        apply_entry_style(search_entry)
        search_entry.pack(side='left', padx=GUI_SPACING['small'], pady=GUI_SPACING['medium'])
        
        help_label = tk.Label(search_frame, 
                             text="(Search by Check Number or Logger Name)",
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.pack(side='left', padx=GUI_SPACING['small'])
        
        # Clear button
        clear_btn = tk.Button(search_frame, text="✕ Clear", command=self.clear_search)
        apply_button_style(clear_btn, 'secondary')
        clear_btn.config(width=8)
        clear_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        # Bind search
        self.search_var.trace("w", lambda *args: self.on_search())
        
        # Table frame
        table_frame = tk.Frame(self)
        apply_frame_style(table_frame, 'content')
        table_frame.pack(fill='both', expand=True, 
                        padx=GUI_SPACING['large'], pady=(GUI_SPACING['large'],0))
        
        # Create Treeview
        columns = ('Check_No', 'Check_Amount', 'Date_Paid', 'Logger_Name', 'Week_ID')
        self.tree = ttk.Treeview(table_frame, columns=columns, 
                                show='headings', height=20)
        
        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        # Grid layout
        self.tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Configure columns
        columns_config = {
            #'ID': ('ID', 60, 'center'),
            'Check_No': ('Check #', 100, 'center'),
            'Check_Amount': ('Amount', 120, 'e'),
            'Date_Paid': ('Date Paid', 110, 'center'),
            'Logger_Name': ('Logger Name', 200, 'w'),
            'Week_ID': ('Week ID', 100, 'center')
        }
        
        for col, (heading, width, anchor) in columns_config.items():
            self.tree.heading(col, text=heading, 
                            command=lambda c=col: self.treeview_sort_column(c, False))
            self.tree.column(col, width=width, anchor=anchor)

        # Button frame
        button_frame = tk.Frame(self)
        apply_frame_style(button_frame, 'main')
        button_frame.pack(fill='x', padx=GUI_SPACING['large'], pady=GUI_SPACING['medium'])

        edit_btn = tk.Button(button_frame, text="Edit Selected", command=self.edit_selected)
        apply_button_style(edit_btn, 'primary')
        edit_btn.pack(side='left', padx=GUI_SPACING['small'])

        delete_btn = tk.Button(button_frame, text="Delete Selected", command=self.delete_selected)
        apply_button_style(delete_btn, 'secondary')
        delete_btn.pack(side='left', padx=GUI_SPACING['small'])

        refresh_btn = tk.Button(button_frame, text="Refresh", command=self.load_data)
        apply_button_style(refresh_btn, 'secondary')
        refresh_btn.pack(side='left', padx=GUI_SPACING['small'])

        close_btn = tk.Button(button_frame, text="Close", command=self.destroy)
        apply_button_style(close_btn, 'secondary')
        close_btn.pack(side='left', padx=GUI_SPACING['small'])
    
    def load_data(self):
        """Load paid_out records into treeview."""
        # Clear existing items
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        # Fetch data with logger name joined
        query = """
            SELECT 
                p.ID,
                p.Check_No,
                p.Check_Amount,
                p.Date_PaidOLD,
                p.Date_Paid,
                p.Logger_ID,
                l.LoggerName,
                p.Week_ID
            FROM paid_out p
            LEFT JOIN loggers l ON p.Logger_ID = l.Logger_ID
            ORDER BY p.Date_Paid DESC, p.Check_No DESC
        """
        
        headers, rows = self.execute_query(query)
        
        # Store data for searching
        self.data = rows
        
        # Populate tree
        for row in rows:
            # Format the data for display - skip Logger_ID (index 5)
            display_row = [
                #row[0],  # ID
                row[1],  # Check_No
                f"${float(row[2]):,.2f}" if row[2] else "",  # Check_Amount
                row[4],  # Date_Paid
                # Skip row[5] - Logger_ID
                row[6],  # Logger_Name
                row[7]   # Week_ID
            ]
            
            self.tree.insert("", "end", values=display_row)
        
        if not rows:
            messagebox.showinfo("Info", "No paid out records found.", parent=self)
        
    def on_search(self):
        """Filter table based on search text."""
        search_text = self.search_var.get().lower().strip()
        
        # Clear tree
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        if not search_text:
            # Show all if search is empty
            for row in self.data:
                display_row = [
                #   row[0],  # ID
                    row[1],  # Check_No
                    f"${float(row[2]):,.2f}" if row[2] else "",  # Check_Amount
                    row[4],  # Date_Paid
                    # Skip row[5] - Logger_ID
                    row[6],  # Logger_Name
                    row[7]   # Week_ID
                ]
                self.tree.insert("", "end", values=display_row)
            return
        
        # Filter data
        for row in self.data:
            check_no = str(row[1] or '').lower()
            logger_name = str(row[6] or '').lower()  # Index 6 is Logger_Name
            
            if search_text in check_no or search_text in logger_name:
                display_row = [
                #    row[0],  # ID
                    row[1],  # Check_No
                    f"${float(row[2]):,.2f}" if row[2] else "",  # Check_Amount
                    row[4],  # Date_Paid
                    # Skip row[5] - Logger_ID
                    row[6],  # Logger_Name
                    row[7]   # Week_ID
                ]
                self.tree.insert("", "end", values=display_row)
        
    def clear_search(self):
        """Clear search field."""
        self.search_var.set("")
    
    def treeview_sort_column(self, col, reverse):
        """Sort tree contents when a column header is clicked."""
        data_list = [(self.tree.set(k, col), k) for k in self.tree.get_children('')]
        
        # Remove $ and commas for amount sorting
        if col == 'Check_Amount':
            data_list = [(float(val.replace('$', '').replace(',', '')) if val and val != 'None' else 0, k) 
                        for val, k in data_list]
        
        try:
            data_list.sort(key=lambda t: float(t[0]) if t[0] and str(t[0]) != 'None' else 0, reverse=reverse)
        except (ValueError, TypeError):
            data_list.sort(key=lambda t: str(t[0]).lower() if t[0] else "", reverse=reverse)
        
        for index, (val, k) in enumerate(data_list):
            self.tree.move(k, '', index)
        
        self.tree.heading(col, command=lambda: self.treeview_sort_column(col, not reverse))
        
        # Get original heading text without sort indicator
        original_heading = col.replace('_', ' ').title()
        if col in ['ID', 'Check_No', 'Logger_ID', 'Week_ID']:
            # Use the custom headings
            headings_map = {
                'ID': 'ID',
                'Check_No': 'Check #',
                'Check_Amount': 'Amount',
                'Date_PaidOLD': 'Date Paid OLD',
                'Date_Paid': 'Date Paid',
                'Logger_ID': 'Logger ID',
                'Logger_Name': 'Logger Name',
                'Week_ID': 'Week ID'
            }
            original_heading = headings_map.get(col, original_heading)
        
        heading_text = original_heading + (" ▼" if reverse else " ▲")
        self.tree.heading(col, text=heading_text)

    def edit_selected(self):
        """Edit the selected paid out record."""
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a record to edit.")
            return
        
        # Get the values from the tree
        item_values = self.tree.item(selected_item[0], "values")
        
        # Find the corresponding row in self.data to get the ID
        # Match by Check_No (index 1 in data, index 0 in display)
        check_no = item_values[0]
        
        record_id = None
        full_record = None
        for row in self.data:
            if str(row[1]) == str(check_no):
                record_id = row[0]  # ID is at index 0
                full_record = row
                break
        
        if not record_id:
            messagebox.showerror("Error", "Could not find record ID.")
            return
        
        # Open edit form
        EditPaidOutForm(self, self.execute_query, record_id, full_record, self.load_data)

    def delete_selected(self):
        """Delete the selected paid out record."""
        selected_item = self.tree.selection()
        if not selected_item:
            messagebox.showwarning("No Selection", "Please select a record to delete.")
            return
        
        # Get the values from the tree
        item_values = self.tree.item(selected_item[0], "values")
        
        # Find the corresponding row in self.data to get the ID
        check_no = item_values[0]
        
        record_id = None
        logger_name = None
        check_amount = None
        for row in self.data:
            if str(row[1]) == str(check_no):
                record_id = row[0]  # ID
                check_amount = row[2]  # Check_Amount
                logger_name = row[6]  # Logger_Name
                break
        
        if not record_id:
            messagebox.showerror("Error", "Could not find record ID.")
            return
        
        # Confirmation dialog
        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete this paid out record?\n\n"
            f"Check #: {check_no}\n"
            f"Logger: {logger_name}\n"
            f"Amount: ${float(check_amount):,.2f}\n\n"
            f"This action cannot be undone.",
            icon='warning'
        )
        
        if not confirm:
            return
        
        # Delete from database
        delete_query = "DELETE FROM paid_out WHERE ID = %s"
        result = self.execute_query(delete_query, (record_id,), fetch=False)
        
        if result:
            messagebox.showinfo("Success", "Record deleted successfully!")
            # Remove from tree
            self.tree.delete(selected_item[0])
            # Remove from data list
            self.data = [row for row in self.data if row[0] != record_id]
        else:
            messagebox.showerror("Error", "Failed to delete record.")

class EditPaidOutForm(tk.Toplevel):
    """Form for editing a paid_out record."""
    
    def __init__(self, parent, execute_query_func, record_id, record_data, refresh_callback):
        super().__init__(parent)
        self.title("Edit Paid Out Record")
        self.geometry("500x400")
        self.configure(bg=GUI_COLORS['bg_main'])
        
        self.execute_query = execute_query_func
        self.record_id = record_id
        self.refresh_callback = refresh_callback
        
        # Extract data from record
        # record_data: (ID, Check_No, Check_Amount, Date_PaidOLD, Date_Paid, Logger_ID, LoggerName, Week_ID)
        self.check_no = record_data[1]
        self.check_amount = record_data[2]
        self.date_paid = record_data[4]
        self.logger_id = record_data[5]
        self.logger_name = record_data[6]
        self.week_id = record_data[7]
        
        setup_gui_styles()
        self.build_ui()
    
    def build_ui(self):
        """Build the edit form UI."""
        # Header
        header_frame = tk.Frame(self)
        apply_frame_style(header_frame, 'header')
        header_frame.pack(fill='x', padx=0, pady=0)
        
        header_label = tk.Label(header_frame, text="Edit Paid Out Record")
        apply_label_style(header_label, 'header')
        header_label.pack(pady=GUI_SPACING['medium'])
        
        # Form frame
        form_frame = tk.Frame(self)
        apply_frame_style(form_frame, 'content')
        form_frame.pack(fill='both', expand=True, padx=GUI_SPACING['large'], pady=GUI_SPACING['large'])
        
        row = 0
        
        # Logger Name (read-only display)
        tk.Label(form_frame, text="Logger Name:").grid(row=row, column=0, sticky='w', pady=GUI_SPACING['small'])
        logger_label = tk.Label(form_frame, text=self.logger_name, fg=GUI_COLORS['text_secondary'])
        apply_label_style(logger_label, 'standard')
        logger_label.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'])
        row += 1
        
        # Check Number
        tk.Label(form_frame, text="Check Number:").grid(row=row, column=0, sticky='w', pady=GUI_SPACING['small'])
        self.check_no_var = tk.StringVar(value=self.check_no)
        check_no_entry = tk.Entry(form_frame, textvariable=self.check_no_var, width=30)
        apply_entry_style(check_no_entry)
        check_no_entry.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'])
        row += 1
        
        # Check Amount
        tk.Label(form_frame, text="Check Amount:").grid(row=row, column=0, sticky='w', pady=GUI_SPACING['small'])
        self.check_amount_var = tk.StringVar(value=str(self.check_amount))
        amount_entry = tk.Entry(form_frame, textvariable=self.check_amount_var, width=30)
        apply_entry_style(amount_entry)
        amount_entry.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'])
        row += 1
        
        # Date Paid
        tk.Label(form_frame, text="Date Paid:").grid(row=row, column=0, sticky='w', pady=GUI_SPACING['small'])
        self.date_paid_var = tk.StringVar(value=self.date_paid)
        date_entry = tk.Entry(form_frame, textvariable=self.date_paid_var, width=30)
        apply_entry_style(date_entry)
        date_entry.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'])
        
        tk.Label(form_frame, text="(YYYY-MM-DD)", font=GUI_FONTS['small'], 
                fg=GUI_COLORS['text_secondary'], bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=2, sticky='w', padx=GUI_SPACING['small'])
        row += 1
        
        # Week ID
        tk.Label(form_frame, text="Week ID:").grid(row=row, column=0, sticky='w', pady=GUI_SPACING['small'])
        self.week_id_var = tk.StringVar(value=self.week_id)
        week_entry = tk.Entry(form_frame, textvariable=self.week_id_var, width=30)
        apply_entry_style(week_entry)
        week_entry.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'])
        row += 1
        
        # Button frame
        button_frame = tk.Frame(self)
        apply_frame_style(button_frame, 'main')
        button_frame.pack(fill='x', padx=GUI_SPACING['large'], pady=GUI_SPACING['medium'])
        
        save_btn = tk.Button(button_frame, text="Save Changes", command=self.save_changes)
        apply_button_style(save_btn, 'primary')
        save_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        cancel_btn = tk.Button(button_frame, text="Cancel", command=self.destroy)
        apply_button_style(cancel_btn, 'secondary')
        cancel_btn.pack(side='left', padx=GUI_SPACING['small'])
    
    def save_changes(self):
        """Save the edited record to database."""
        try:
            # Validate inputs
            check_no = self.check_no_var.get().strip()
            check_amount = float(self.check_amount_var.get().strip())
            date_paid = self.date_paid_var.get().strip()
            week_id = self.week_id_var.get().strip()
            
            if not all([check_no, date_paid, week_id]):
                messagebox.showerror("Validation Error", "All fields are required.")
                return
            
            # Update query
            update_query = """
                UPDATE paid_out 
                SET Check_No = %s, 
                    Check_Amount = %s, 
                    Date_Paid = %s, 
                    Week_ID = %s
                WHERE ID = %s
            """
            
            result = self.execute_query(update_query, 
                                       (check_no, check_amount, date_paid, week_id, self.record_id), 
                                       fetch=False)
            
            if result:
                messagebox.showinfo("Success", "Record updated successfully!")
                self.refresh_callback()
                self.destroy()
            else:
                messagebox.showerror("Error", "Failed to update record.")
                
        except ValueError:
            messagebox.showerror("Validation Error", "Check Amount must be a valid number.")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")

class AddPaidOutForm(BaseForm):
    """Form for adding a new paid_out record."""
    
    def __init__(self, parent, execute_query_func, load_loggers_func, load_weeks_func):
        super().__init__(parent, "Add Paid Out Record")
        
        self.geometry("500x600")
        
        # Store function references
        self.execute_query = execute_query_func
        self.load_loggers = load_loggers_func
        self.load_weeks = load_weeks_func
        
        # Load dropdown data
        self.logger_ids, self.logger_names = self.load_loggers()
        self.week_list = self.load_weeks()
        
        # Create header
        self.create_header("Add Paid Out Record")
        
        # Create content frame
        content = self.create_content_frame()
        
        # Variables
        self.logger_var = tk.StringVar()
        self.check_no_var = tk.StringVar()
        self.check_amount_var = tk.StringVar()
        self.week_var = tk.StringVar()
        
        # Build form
        self.build_form(content)
        
        # Center window
        self.center_window()
    
    def build_form(self, content):
        """Build the form layout."""
        row = 0
        
        # Logger
        self.create_label(content, "Logger: *", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        # Use AutocompleteEntry for logger
        self.combo_logger = AutocompleteCombobox(content, self.logger_names, width=30)
        self.combo_logger.grid(row=row, column=1, sticky='w',
                              padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.logger_var = self.combo_logger.var
        self.combo_logger.focus()
        row += 1
        
        # Check Number
        self.create_label(content, "Check Number: *", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        check_entry = self.create_entry(content, width=20)
        check_entry.config(textvariable=self.check_no_var)
        check_entry.grid(row=row, column=1, sticky='w',
                        padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Check Amount
        self.create_label(content, "Check Amount: *", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        amount_entry = self.create_entry(content, width=20)
        amount_entry.config(textvariable=self.check_amount_var)
        amount_entry.grid(row=row, column=1, sticky='w',
                         padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Amount help
        help_label = tk.Label(content, text="Enter amount without $ sign (e.g., 1234.56)",
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.grid(row=row, column=1, sticky='w', padx=GUI_SPACING['medium'])
        row += 1
        
        # Date Paid
        self.create_label(content, "Date Paid: *", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        self.date_entry = DateEntry(content, width=18,
                                    background=GUI_COLORS['bg_button'],
                                    foreground='white',
                                    borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_entry.grid(row=row, column=1, sticky='w',
                            padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Date help
        help_label = tk.Label(content, text="Click calendar or type date",
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.grid(row=row, column=1, sticky='w', padx=GUI_SPACING['medium'])
        row += 1
        
        # Week (optional)
        self.create_label(content, "Week:", 'normal').grid(
            row=row, column=0, sticky='e', padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        week_combo = ttk.Combobox(content, textvariable=self.week_var,
                                  values=self.week_list, width=18)
        week_combo.grid(row=row, column=1, sticky='w',
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        row += 1
        
        # Week help
        help_label = tk.Label(content, text="Optional - select associated week",
                             font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                             bg=GUI_COLORS['bg_frame'])
        help_label.grid(row=row, column=1, sticky='w', padx=GUI_SPACING['medium'])
        row += 1
        
        # Required fields note
        required_label = tk.Label(content, text="* Required fields",
                                 font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                                 bg=GUI_COLORS['bg_frame'], anchor='w')
        required_label.grid(row=row, column=0, columnspan=2, sticky='w',
                           padx=GUI_SPACING['medium'], pady=(GUI_SPACING['medium'], 0))
        row += 1
        
        # Create button frame
        button_frame = self.create_button_frame()
        
        # Buttons
        self.create_button(button_frame, "Save Record", self.save_record, 'primary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Clear", self.clear_fields, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
        self.create_button(button_frame, "Cancel", self.destroy, 'secondary').pack(
            side='left', padx=GUI_SPACING['small'])
    
    def center_window(self):
        """Center the window on screen."""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'+{x}+{y}')
    
    def clear_fields(self):
        """Clear all form fields."""
        self.combo_logger.set("")
        self.check_no_var.set("")
        self.check_amount_var.set("")
        self.date_entry.set_date(datetime.now())
        self.week_var.set("")
        self.combo_logger.focus()
    
    def save_record(self):
        """Save paid_out record to database."""
        # Validate logger
        selected_logger = self.combo_logger.get()
        if not selected_logger:
            messagebox.showwarning("Missing Logger",
                                 "Please select a logger.",
                                 parent=self)
            return
        
        # Get logger ID
        try:
            index = self.logger_names.index(selected_logger)
            logger_id = self.logger_ids[index]
        except ValueError:
            messagebox.showerror("Error", "Selected logger not found.", parent=self)
            return
        
        # Validate check number
        check_no = self.check_no_var.get().strip()
        if not check_no:
            messagebox.showwarning("Missing Check Number",
                                 "Please enter a check number.",
                                 parent=self)
            return
        
        # Validate check amount
        check_amount_str = self.check_amount_var.get().strip()
        if not check_amount_str:
            messagebox.showwarning("Missing Check Amount",
                                 "Please enter a check amount.",
                                 parent=self)
            return
        
        try:
            check_amount = float(check_amount_str)
            if check_amount <= 0:
                messagebox.showwarning("Invalid Amount",
                                     "Check amount must be greater than 0.",
                                     parent=self)
                return
        except ValueError:
            messagebox.showwarning("Invalid Amount",
                                 "Check amount must be a valid number.",
                                 parent=self)
            return
        
        # Get date
        try:
            date_paid = self.date_entry.get_date()
            date_str = date_paid.strftime('%Y-%m-%d')
        except:
            messagebox.showerror("Invalid Date",
                               "Please select a valid date.",
                               parent=self)
            return
        
        # Get week (optional)
        week_id = self.week_var.get().strip() or None
        
        # Collect form data
        values = (
            check_no,
            check_amount,
            date_str,
            date_str,  # Date_PaidOLD - using same date
            logger_id,
            week_id
        )
        
        try:
            affected = self.execute_query(
                """INSERT INTO paid_out 
                   (Check_No, Check_Amount, Date_Paid, Date_PaidOLD, Logger_ID, Week_ID)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                values,
                fetch=False
            )
            
            if affected:
                messagebox.showinfo("Success",
                                  "Paid out record saved successfully!",
                                  parent=self)
                self.clear_fields()
        except Exception as e:
            messagebox.showerror("Database Error",
                               f"Error saving record: {str(e)}",
                               parent=self)

class ReportsDashboardWindow(tk.Toplevel):
    """Reports dashboard window with filters and report generation."""
    
    def __init__(self, parent, load_loggers_func, load_weeks_func,
                 weekly_log_report_func, logger_summary_report_func,
                 contract_summary_report_func, cords_summary_report_func, audit_report_func):
        super().__init__(parent)
        self.title("Reports Dashboard")
        self.geometry("700x800")
        self.configure(bg=GUI_COLORS['bg_main'])
        
        # Store function references
        self.load_loggers = load_loggers_func
        self.load_weeks = load_weeks_func
        self.weekly_log_report = weekly_log_report_func
        self.logger_summary_report = logger_summary_report_func
        self.contract_summary_report = contract_summary_report_func
        self.cords_summary_report = cords_summary_report_func
        self.audit_report = audit_report_func
        
        # Setup styles
        setup_gui_styles()
        
        # Load data
        self.logger_ids, self.logger_names = self.load_loggers()
        self.week_list = self.load_weeks()
        
        self.build_ui()
    
    def build_ui(self):
        """Build the UI components."""
        # Header
        header_frame = tk.Frame(self)
        apply_frame_style(header_frame, 'header')
        header_frame.pack(fill='x', padx=0, pady=0)
        
        header_label = tk.Label(header_frame, text="📊 Reports Dashboard")
        apply_label_style(header_label, 'header')
        header_label.pack(pady=GUI_SPACING['medium'])
        
        # Main container
        main_container = tk.Frame(self)
        apply_frame_style(main_container, 'main')
        main_container.pack(fill='both', expand=True, 
                          padx=GUI_SPACING['large'], pady=GUI_SPACING['large'])
        
        # Filter Section
        filter_frame = tk.LabelFrame(main_container, text=" Filter Options ",
                                    font=GUI_FONTS['subheader'],
                                    bg=GUI_COLORS['bg_frame'],
                                    fg=GUI_COLORS['text_primary'],
                                    relief='solid', bd=1)
        filter_frame.pack(fill='x', pady=(0, GUI_SPACING['large']))
        
        # Inner padding frame
        filter_content = tk.Frame(filter_frame)
        apply_frame_style(filter_content, 'content')
        filter_content.pack(fill='x', padx=GUI_SPACING['large'], pady=GUI_SPACING['large'])
        
        # Variables
        self.logger_var = tk.StringVar()
        self.week_var = tk.StringVar()
        self.use_date_range_var = tk.BooleanVar(value=False)
        
        # Logger selection
        logger_label = tk.Label(filter_content, text="Logger:")
        apply_label_style(logger_label, 'normal')
        logger_label.grid(row=0, column=0, sticky='e', 
                         padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        combo_logger = ttk.Combobox(filter_content, textvariable=self.logger_var,
                                    values=self.logger_names, width=40)
        combo_logger.grid(row=0, column=1, sticky='w', 
                         padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        # Week selection
        week_label = tk.Label(filter_content, text="Week:")
        apply_label_style(week_label, 'normal')
        week_label.grid(row=1, column=0, sticky='e', 
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        combo_week = ttk.Combobox(filter_content, textvariable=self.week_var,
                                  values=self.week_list, width=40)
        combo_week.grid(row=1, column=1, sticky='w', 
                       padx=GUI_SPACING['medium'], pady=GUI_SPACING['small'])
        
        # OR separator
        separator_frame = tk.Frame(filter_content, bg=GUI_COLORS['bg_frame'])
        separator_frame.grid(row=2, column=0, columnspan=2, pady=GUI_SPACING['medium'])
        
        tk.Frame(separator_frame, bg='#cccccc', height=1, width=100).pack(side='left', padx=5)
        or_label = tk.Label(separator_frame, text="OR",
                           font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                           bg=GUI_COLORS['bg_frame'])
        or_label.pack(side='left', padx=10)
        tk.Frame(separator_frame, bg='#cccccc', height=1, width=100).pack(side='left', padx=5)
        
        # Date range checkbox
        date_check = tk.Checkbutton(filter_content, text="Use Date Range",
                                   variable=self.use_date_range_var,
                                   font=GUI_FONTS['label_bold'],
                                   bg=GUI_COLORS['bg_frame'],
                                   activebackground=GUI_COLORS['bg_frame'],
                                   fg=GUI_COLORS['text_primary'],
                                   selectcolor=GUI_COLORS['bg_frame'])
        date_check.grid(row=3, column=0, columnspan=2, pady=GUI_SPACING['small'])
        
        # Date range selection
        date_frame = tk.Frame(filter_content, bg=GUI_COLORS['bg_frame'])
        date_frame.grid(row=4, column=0, columnspan=2, pady=GUI_SPACING['small'])
        
        from_label = tk.Label(date_frame, text="From:",
                             font=GUI_FONTS['label'], fg=GUI_COLORS['text_primary'],
                             bg=GUI_COLORS['bg_frame'])
        from_label.pack(side='left', padx=(0, 5))
        
        self.start_date_entry = DateEntry(date_frame, width=15,
                                         background=GUI_COLORS['bg_button'],
                                         foreground='white',
                                         borderwidth=2, date_pattern='mm-dd-yyyy')
        self.start_date_entry.pack(side='left', padx=5)
        
        to_label = tk.Label(date_frame, text="To:",
                           font=GUI_FONTS['label'], fg=GUI_COLORS['text_primary'],
                           bg=GUI_COLORS['bg_frame'])
        to_label.pack(side='left', padx=(15, 5))
        
        self.end_date_entry = DateEntry(date_frame, width=15,
                                       background=GUI_COLORS['bg_button'],
                                       foreground='white',
                                       borderwidth=2, date_pattern='mm-dd-yyyy')
        self.end_date_entry.pack(side='left', padx=5)

        # Reports Section (SCROLLABLE)
        reports_frame = tk.LabelFrame(
            main_container,
            text=" Available Reports ",
            font=GUI_FONTS['subheader'],
            bg=GUI_COLORS['bg_frame'],
            fg=GUI_COLORS['text_primary'],
            relief='solid',
            bd=1
        )
        reports_frame.pack(fill='both', expand=True)

        canvas = tk.Canvas(
            reports_frame,
            bg=GUI_COLORS['bg_frame'],
            highlightthickness=0
        )
        canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(
            reports_frame,
            orient="vertical",
            command=canvas.yview
        )
        scrollbar.pack(side="right", fill="y")

        canvas.configure(yscrollcommand=scrollbar.set)

        # --- Inner frame inside canvas ---
        reports_content = tk.Frame(canvas, bg=GUI_COLORS['bg_frame'])

        # Create the inner window and keep reference
        inner_window = canvas.create_window((0, 0), window=reports_content, anchor="nw")

        # --- Autosize inner frame to canvas width ---
        def resize_inner_frame(event):
            canvas.itemconfig(inner_window, width=event.width)

        canvas.bind("<Configure>", resize_inner_frame)

        # --- Auto-adjust scrollregion ---
        def update_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        reports_content.bind("<Configure>", update_scroll_region)

        # --- Mousewheel scrolling ---
        def _on_mouse_wheel(event):
            canvas.yview_scroll(-1 * (event.delta // 120), "units")

        canvas.bind_all("<MouseWheel>", _on_mouse_wheel)



        # --- END scrollable section setup ---


        # --------- Add Report Buttons Here ----------
        btn1 = tk.Button(reports_content, text="📋  Individual Weekly Log Reports",
                         command=lambda: self.run_logger_report(use_breaks=True))
        apply_button_style(btn1, 'primary')
        btn1.config(width=35)
        btn1.pack(pady=GUI_SPACING['small'])

        btn2 = tk.Button(reports_content, text="📋  Weekly Log Report (Continuous)",
                         command=lambda: self.run_logger_report(use_breaks=False))
        apply_button_style(btn2, 'primary')
        btn2.config(width=35)
        btn2.pack(pady=GUI_SPACING['small'])

        btn3 = tk.Button(reports_content, text="💰  Detailed Cost by Logger",
                         command=self.run_summary_report)
        apply_button_style(btn3, 'primary')
        btn3.config(width=35)
        btn3.pack(pady=GUI_SPACING['small'])

        btn4 = tk.Button(reports_content, text="🚛  Detailed Cost by Contractor",
                         command=self.run_contract_summary_report)
        apply_button_style(btn4, 'primary')
        btn4.config(width=35)
        btn4.pack(pady=GUI_SPACING['small'])

        btn5 = tk.Button(reports_content, text="📊  Cords Summary Report",
                         command=self.run_cords_summary_report)
        apply_button_style(btn5, 'primary')
        btn5.config(width=35)
        btn5.pack(pady=GUI_SPACING['small'])

        btn6 = tk.Button(reports_content, text="📊  Audit Report",
                         command=self.run_audit_report)
        apply_button_style(btn6, 'primary')
        btn6.config(width=35)
        btn6.pack(pady=GUI_SPACING['small'])

        # Close button
        close_btn = tk.Button(main_container, text="✕  Close", command=self.destroy)
        apply_button_style(close_btn, 'secondary')
        close_btn.config(width=35)
        close_btn.pack(pady=GUI_SPACING['medium'])

   
    def run_logger_report(self, use_breaks=True):
        """Run weekly logger report."""
        selected_logger = self.logger_var.get()
        selected_week = self.week_var.get()
        
        using_week = bool(selected_week)
        using_dates = self.use_date_range_var.get()
        
        if not selected_logger and not using_week and not using_dates:
            messagebox.showwarning("Missing Filters",
                                 "Please select at least a logger, week, or enable date range.",
                                 parent=self)
            return
        
        if using_week and using_dates:
            messagebox.showwarning("Too Many Filters",
                                 "Please use either Week OR Date Range, not both.",
                                 parent=self)
            return
        
        logger_id = None
        if selected_logger:
            try:
                index = self.logger_names.index(selected_logger)
                logger_id = self.logger_ids[index]
            except ValueError:
                messagebox.showerror("Error", "Selected logger not found.", parent=self)
                return
        
        if using_dates:
            start_date = self.start_date_entry.get_date()
            end_date = self.end_date_entry.get_date()
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            self.weekly_log_report(
                week_code=None,
                logger_id=logger_id,
                use_page_breaks=use_breaks,
                start_date=start_str,
                end_date=end_str
            )
        else:
            self.weekly_log_report(
                week_code=selected_week or None,
                logger_id=logger_id,
                use_page_breaks=use_breaks
            )
    
    def run_summary_report(self):
        """Run logger summary report."""
        selected_logger = self.logger_var.get()
        selected_week = self.week_var.get()
        using_dates = self.use_date_range_var.get()
        using_week = bool(selected_week)
        
        if not selected_logger and not using_dates and not using_week:
            messagebox.showwarning("Missing Filters",
                                 "Please select at least a logger, week, or date range.",
                                 parent=self)
            return
        
        if using_week and using_dates:
            messagebox.showwarning("Too Many Filters",
                                 "Please use either Week OR Date Range, not both.",
                                 parent=self)
            return
        
        logger_id = None
        if selected_logger:
            try:
                index = self.logger_names.index(selected_logger)
                logger_id = self.logger_ids[index]
            except ValueError:
                messagebox.showerror("Error", "Selected logger not found.", parent=self)
                return
        
        if using_dates:
            start_date = self.start_date_entry.get_date()
            end_date = self.end_date_entry.get_date()
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            self.logger_summary_report(start_date=start_str, end_date=end_str, logger_id=logger_id)
        elif using_week:
            self.logger_summary_report(week_code=selected_week, logger_id=logger_id)
        else:
            self.logger_summary_report(logger_id=logger_id)
    
    def run_contract_summary_report(self):
        """Run contract summary report."""
        selected_logger = self.logger_var.get()
        selected_week = self.week_var.get()
        using_dates = self.use_date_range_var.get()
        using_week = bool(selected_week)
        
        if not selected_logger and not using_dates and not using_week:
            messagebox.showwarning("Missing Filters",
                                 "Please select at least a logger, week, or date range.",
                                 parent=self)
            return
        
        if using_week and using_dates:
            messagebox.showwarning("Too Many Filters",
                                 "Please use either Week OR Date Range, not both.",
                                 parent=self)
            return
        
        logger_id = None
        if selected_logger:
            try:
                index = self.logger_names.index(selected_logger)
                logger_id = self.logger_ids[index]
            except ValueError:
                messagebox.showerror("Error", "Selected logger not found.", parent=self)
                return
        
        if using_dates:
            start_date = self.start_date_entry.get_date()
            end_date = self.end_date_entry.get_date()
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            self.contract_summary_report(start_date=start_str, end_date=end_str, logger_id=logger_id)
        elif using_week:
            self.contract_summary_report(week_code=selected_week, logger_id=logger_id)
        else:
            self.contract_summary_report(logger_id=logger_id)

    def run_cords_summary_report(self):
        """Run cords summary report."""
        selected_week = self.week_var.get()
        using_dates = self.use_date_range_var.get()
        using_week = bool(selected_week)
        
        if not using_dates and not using_week:
            messagebox.showwarning("Missing Filters",
                                 "Please select a week or date range.",
                                 parent=self)
            return
        
        if using_week and using_dates:
            messagebox.showwarning("Too Many Filters",
                                 "Please use either Week OR Date Range, not both.",
                                 parent=self)
            return
        
        if using_dates:
            start_date = self.start_date_entry.get_date()
            end_date = self.end_date_entry.get_date()
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            self.cords_summary_report(start_date=start_str, end_date=end_str)
        elif using_week:
            self.cords_summary_report(week_code=selected_week)


    def run_audit_report(self):
        """Run the audit report."""
        selected_logger = self.logger_var.get()  # Changed from self.combo_logger.get()
        selected_week = self.week_var.get()       # Changed from self.combo_week.get()
        using_dates = self.use_date_range_var.get()
        
        # Determine which filters to use
        logger_id = None
        if selected_logger:
            try:
                index = self.logger_names.index(selected_logger)
                logger_id = self.logger_ids[index]
            except ValueError:
                pass
        
        if using_dates:
            start_date = self.start_date_entry.get_date().strftime('%Y-%m-%d')
            end_date = self.end_date_entry.get_date().strftime('%Y-%m-%d')
            self.audit_report(start_date=start_date, end_date=end_date, logger_id=logger_id)
        elif selected_week:
            self.audit_report(week_code=selected_week, logger_id=logger_id)
        else:
            self.audit_report(logger_id=logger_id)

class SearchExportSlipsForm(tk.Toplevel):
    """Form for searching and exporting scale slip records with multiple filters."""
    
    def __init__(self, parent, execute_query_func, load_loggers_func):
        super().__init__(parent)
        self.title("Search & Export Scale Slips")
        self.geometry("900x800")
        self.configure(bg=GUI_COLORS['bg_main'])
        
        self.execute_query = execute_query_func
        self.load_loggers = load_loggers_func
        
        # Data storage
        self.search_results = []

        # Load dropdown values from database
        self.load_dropdown_values()
        
        setup_gui_styles()
        self.build_ui()

    def load_dropdown_values(self):
        """Load unique values from database for dropdown filters."""
        try:
            # Get unique types
            _, types = self.execute_query("SELECT DISTINCT Type FROM log_entry WHERE Type IS NOT NULL ORDER BY Type")
            self.types = ['All Types'] + [row[0] for row in types if row[0]]
            
            # Get unique species
            _, species = self.execute_query("SELECT DISTINCT Species FROM log_entry WHERE Species IS NOT NULL ORDER BY Species")
            self.species = ['All Species'] + [row[0] for row in species if row[0]]
            
            # Get unique sizes
            _, sizes = self.execute_query("SELECT DISTINCT Size FROM log_entry WHERE Size IS NOT NULL ORDER BY Size")
            self.sizes = ['All Sizes'] + [row[0] for row in sizes if row[0]]
            
            # Get unique lengths
            _, lengths = self.execute_query("SELECT DISTINCT Length FROM log_entry WHERE Length IS NOT NULL ORDER BY Length")
            self.lengths = ['All Lengths'] + [row[0] for row in lengths if row[0]]

            # Get unique weeks
            _, weeks = self.execute_query("SELECT DISTINCT Week_Code FROM log_entry WHERE Week_Code IS NOT NULL ORDER BY Week_Code DESC")
            self.weeks = ['All Weeks'] + [row[0] for row in weeks if row[0]]
            
            
        except Exception as e:
            # Fallback to defaults if database query fails
            self.types = ['All Types', 'Hardwood', 'Softwood', 'Pulp']
            self.species = ['All Species', 'Oak', 'Maple', 'Cherry', 'Ash', 'Pine', 'Hemlock']
            self.sizes = ['All Sizes', 'Small', 'Medium', 'Large']
            self.lengths = ['All Lengths', '8', '10', '12', '14', '16']
            self.weeks = ['All Weeks']
            messagebox.showwarning("Warning", f"Could not load filter values from database:\n{str(e)}\nUsing defaults.")
    
    def build_ui(self):
        """Build the search form UI."""
        # Header
        header_frame = tk.Frame(self)
        apply_frame_style(header_frame, 'header')
        header_frame.pack(fill='x', padx=0, pady=0)
        
        header_label = tk.Label(header_frame, text="Search & Export Scale Slips")
        apply_label_style(header_label, 'header')
        header_label.pack(pady=GUI_SPACING['medium'])
        
        # Main container with scrollbar
        main_container = tk.Frame(self)
        apply_frame_style(main_container, 'content')
        main_container.pack(fill='both', expand=True, padx=GUI_SPACING['large'], pady=GUI_SPACING['large'])
        
        # Canvas for scrolling
        canvas = tk.Canvas(main_container, bg=GUI_COLORS['bg_frame'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_container, orient='vertical', command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=GUI_COLORS['bg_frame'])
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Search Criteria Frame
        criteria_frame = tk.LabelFrame(scrollable_frame, text="Search Criteria", 
                                       font=GUI_FONTS['header'], bg=GUI_COLORS['bg_frame'],
                                       fg=GUI_COLORS['text_primary'], padx=GUI_SPACING['medium'],
                                       pady=GUI_SPACING['medium'])
        criteria_frame.pack(fill='x', padx=GUI_SPACING['medium'], pady=GUI_SPACING['medium'])
        
        row = 0
        
        # Logger selection
        tk.Label(criteria_frame, text="Logger:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])

        self.logger_var = tk.StringVar()
        logger_combo = ttk.Combobox(criteria_frame, textvariable=self.logger_var, width=30, state='readonly')

        # Load loggers - it returns (logger_ids, logger_names)
        logger_ids, logger_names = self.load_loggers()
        # Store the IDs for later use if needed
        self.logger_ids = logger_ids
        # Add "All Loggers" to the beginning of the names list
        combo_values = ['All Loggers'] + logger_names
        logger_combo['values'] = combo_values
        logger_combo.set('All Loggers')
        logger_combo.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        row += 1

        
        # Type selection
        tk.Label(criteria_frame, text="Type:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])

        self.type_var = tk.StringVar()
        type_combo = ttk.Combobox(criteria_frame, textvariable=self.type_var, width=30, state='readonly')
        type_combo['values'] = self.types  # Use loaded values
        type_combo.set('All Types')
        type_combo.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        row += 1

        # Species selection
        tk.Label(criteria_frame, text="Species:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])

        self.species_var = tk.StringVar()
        species_combo = ttk.Combobox(criteria_frame, textvariable=self.species_var, width=30, state='readonly')
        species_combo['values'] = self.species  # Use loaded values
        species_combo.set('All Species')
        species_combo.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        row += 1

        # Size selection
        tk.Label(criteria_frame, text="Size:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])

        self.size_var = tk.StringVar()
        size_combo = ttk.Combobox(criteria_frame, textvariable=self.size_var, width=30, state='readonly')
        size_combo['values'] = self.sizes  # Use loaded values
        size_combo.set('All Sizes')
        size_combo.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        row += 1

        # Length selection
        tk.Label(criteria_frame, text="Length:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])

        self.length_var = tk.StringVar()
        length_combo = ttk.Combobox(criteria_frame, textvariable=self.length_var, width=30, state='readonly')
        length_combo['values'] = self.lengths  # Use loaded values
        length_combo.set('All Lengths')
        length_combo.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        row += 1
        
        # Week selection
        tk.Label(criteria_frame, text="Week:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])

        self.week_var = tk.StringVar()
        week_combo = ttk.Combobox(criteria_frame, textvariable=self.week_var, width=30, state='readonly')
        week_combo['values'] = self.weeks  # Use loaded values
        week_combo.set('All Weeks')
        week_combo.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        row += 1
        # Date range - Start date
        tk.Label(criteria_frame, text="Start Date:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])
        
        self.start_date_var = tk.StringVar()
        start_date_entry = tk.Entry(criteria_frame, textvariable=self.start_date_var, width=32)
        apply_entry_style(start_date_entry)
        start_date_entry.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        
        tk.Label(criteria_frame, text="(YYYY-MM-DD, optional)", 
                font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                bg=GUI_COLORS['bg_frame']).grid(row=row, column=2, sticky='w', padx=GUI_SPACING['small'])
        row += 1
        
        # Date range - End date
        tk.Label(criteria_frame, text="End Date:", bg=GUI_COLORS['bg_frame']).grid(
            row=row, column=0, sticky='w', pady=GUI_SPACING['small'])
        
        self.end_date_var = tk.StringVar()
        end_date_entry = tk.Entry(criteria_frame, textvariable=self.end_date_var, width=32)
        apply_entry_style(end_date_entry)
        end_date_entry.grid(row=row, column=1, sticky='w', pady=GUI_SPACING['small'], padx=GUI_SPACING['small'])
        
        tk.Label(criteria_frame, text="(YYYY-MM-DD, optional)", 
                font=GUI_FONTS['small'], fg=GUI_COLORS['text_secondary'],
                bg=GUI_COLORS['bg_frame']).grid(row=row, column=2, sticky='w', padx=GUI_SPACING['small'])
        row += 1
        
        # Search button
        search_btn_frame = tk.Frame(criteria_frame, bg=GUI_COLORS['bg_frame'])
        search_btn_frame.grid(row=row, column=0, columnspan=3, pady=GUI_SPACING['medium'])
        
        search_btn = tk.Button(search_btn_frame, text="🔍 Search", command=self.perform_search)
        apply_button_style(search_btn, 'primary')
        search_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        clear_btn = tk.Button(search_btn_frame, text="Clear Filters", command=self.clear_filters)
        apply_button_style(clear_btn, 'secondary')
        clear_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        # Results Frame
        results_frame = tk.LabelFrame(scrollable_frame, text="Search Results", 
                                     font=GUI_FONTS['header'], bg=GUI_COLORS['bg_frame'],
                                     fg=GUI_COLORS['text_primary'], padx=GUI_SPACING['medium'],
                                     pady=GUI_SPACING['medium'])
        results_frame.pack(fill='both', expand=True, padx=GUI_SPACING['medium'], pady=GUI_SPACING['medium'])
        
        # Results summary
        self.results_label = tk.Label(results_frame, text="No search performed yet.", 
                                     font=GUI_FONTS['subheader'], bg=GUI_COLORS['bg_frame'],
                                     fg=GUI_COLORS['text_secondary'])
        self.results_label.pack(pady=GUI_SPACING['small'])
        
        # Results treeview
        tree_frame = tk.Frame(results_frame, bg=GUI_COLORS['bg_frame'])
        tree_frame.pack(fill='both', expand=True)
        
        columns = ('Logger', 'Slip#', 'Date', 'Week', 'Type', 'Species', 'Size', 'Length', 'Cords', 'Price')
        self.results_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=10)
        
        # Configure columns
        column_config = {
            'Logger': ('Logger', 150, 'w'),
            'Slip#': ('Slip #', 80, 'center'),
            'Date': ('Date', 100, 'center'),
            'Week': ('Week', 80, 'center'),
            'Type': ('Type', 100, 'w'),
            'Species': ('Species', 100, 'w'),
            'Size': ('Size', 80, 'center'),
            'Length': ('Length', 80, 'center'),
            'Cords': ('Cords', 80, 'e'),
            'Price': ('Price', 80, 'e')
        }
        
        for col, (heading, width, anchor) in column_config.items():
            self.results_tree.heading(col, text=heading)
            self.results_tree.column(col, width=width, anchor=anchor)
        
        # Scrollbars for results
        vsb = ttk.Scrollbar(tree_frame, orient='vertical', command=self.results_tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.results_tree.xview)
        self.results_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.results_tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # Bottom buttons
        button_frame = tk.Frame(self)
        apply_frame_style(button_frame, 'main')
        button_frame.pack(fill='x', padx=GUI_SPACING['large'], pady=GUI_SPACING['medium'])
        
        export_btn = tk.Button(button_frame, text="📊 Export to CSV", command=self.export_to_csv)
        apply_button_style(export_btn, 'primary')
        export_btn.pack(side='left', padx=GUI_SPACING['small'])
        
        close_btn = tk.Button(button_frame, text="Close", command=self.destroy)
        apply_button_style(close_btn, 'secondary')
        close_btn.pack(side='left', padx=GUI_SPACING['small'])
    
    def clear_filters(self):
        """Clear all filter fields."""
        self.logger_var.set('All Loggers')
        self.type_var.set('All Types')
        self.species_var.set('All Species')
        self.size_var.set('All Sizes')
        self.length_var.set('All Lengths')
        self.week_var.set('All Weeks')
        self.start_date_var.set('')
        self.end_date_var.set('')
        
        # Clear results
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        self.results_label.config(text="Filters cleared. Click Search to see all records.")
        self.search_results = []
    
    def perform_search(self):
        """Perform the search based on selected criteria."""
        # Build the query
        query = """
            SELECT 
                l.LoggerName,
                le.Scale_Slip_Number,
                le.Scale_Date,
                le.Week_Code,
                le.Type,
                le.Species,
                le.Size,
                le.Length,
                le.Cords,
                le.Price,
                le.Comments
            FROM log_entry le
            LEFT JOIN loggers l ON le.Logger_ID = l.Logger_ID
        """
        
        params = []
        conditions = []
        
        # Add filters
        if self.logger_var.get() != 'All Loggers':
            conditions.append("l.LoggerName = %s")
            params.append(self.logger_var.get())
        
        if self.type_var.get() != 'All Types':
            conditions.append("le.Type = %s")
            params.append(self.type_var.get())
        
        if self.species_var.get() != 'All Species':
            conditions.append("le.Species = %s")
            params.append(self.species_var.get())
        
        if self.size_var.get() != 'All Sizes':
            conditions.append("le.Size = %s")
            params.append(self.size_var.get())
        
        if self.length_var.get() != 'All Lengths':
            conditions.append("le.Length = %s")
            params.append(self.length_var.get())
        
        if self.week_var.get().strip() and self.week_var.get() != 'All Weeks':
            conditions.append("le.Week_Code = %s")
            params.append(self.week_var.get().strip())

        if self.start_date_var.get().strip():
            conditions.append("le.Scale_Date >= %s")
            params.append(self.start_date_var.get().strip())
        
        if self.end_date_var.get().strip():
            conditions.append("le.Scale_Date <= %s")
            params.append(self.end_date_var.get().strip())
        
        # Add WHERE clause only if there are conditions
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY l.LoggerName ASC,le.Scale_Date"
        
        # Execute query
        try:
            headers, results = self.execute_query(query, tuple(params) if params else None)
            
            # Clear previous results
            for item in self.results_tree.get_children():
                self.results_tree.delete(item)
            
            # Store results for export
            self.search_results = results
            self.search_headers = headers
            
            # Populate tree
            total_cords = 0
            total_value = 0
            
            for row in results:
                # Display first 10 columns (exclude Comments and Contract_Type from display)
                display_row = row[:10]
                self.results_tree.insert("", "end", values=display_row)
                
                # Calculate totals
                if row[8]:  # Cords
                    total_cords += float(row[8])
                if row[9]:  # Price
                    total_value += float(row[9])
            
            # Update results label
            result_text = f"Found {len(results)} records | Total Cords: {total_cords:,.2f} | Total Value: ${total_value:,.2f}"
            self.results_label.config(text=result_text, fg=GUI_COLORS['text_primary'])
            
            if not results:
                messagebox.showinfo("No Results", "No records found matching the search criteria.")
                
        except Exception as e:
            messagebox.showerror("Search Error", f"An error occurred during search:\n{str(e)}")    

    def export_to_csv(self):
        """Export search results to CSV."""
        if not self.search_results:
            messagebox.showwarning("No Data", "Please perform a search before exporting.")
            return
        
        try:
            from tkinter import filedialog
            import csv
            from datetime import datetime
            import os
            import platform
            import subprocess
            
            file_path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                title="Save CSV File",
                initialfile=f"ScaleSlips_Export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            
            if not file_path:
                return
            
            headers = ['Logger Name', 'Slip #', 'Date', 'Week', 'Type', 'Species', 
                      'Size', 'Length', 'Cords', 'Price', 'Comments']
            
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Write company header
                writer.writerow(['WOODS RUN FOREST PRODUCTS - Scale Slip Export'])
                writer.writerow([f'Export Date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'])
                writer.writerow([])  # Blank row
                
                # Write column headers
                writer.writerow(headers)
                
                # Write data
                writer.writerows(self.search_results)
                
                # Write summary
                writer.writerow([])  # Blank row
                writer.writerow(['SUMMARY'])
                writer.writerow(['Total Records:', len(self.search_results)])
                
                total_cords = sum(float(row[8]) if row[8] else 0 for row in self.search_results)
                total_value = sum(float(row[9]) if row[9] else 0 for row in self.search_results)
                
                writer.writerow(['Total Cords:', f'{total_cords:.2f}'])
                writer.writerow(['Total Value:', f'${total_value:.2f}'])
            
            # Ask if user wants to open the file
            open_file = messagebox.askyesno(
                "Success", 
                f"Data exported successfully to:\n{file_path}\n\nWould you like to open the file now?"
            )
            
            if open_file:
                # Open file with default program (cross-platform)
                if platform.system() == 'Windows':
                    os.startfile(file_path)
                elif platform.system() == 'Darwin':  # macOS
                    subprocess.call(['open', file_path])
                else:  # Linux
                    subprocess.call(['xdg-open', file_path])
            
        except Exception as e:
            messagebox.showerror("Export Error", f"An error occurred during export:\n{str(e)}")

 
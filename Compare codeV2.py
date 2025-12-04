import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import difflib
import ast
import re
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token

# --- THEME COLORS ---
BG_COLOR = "#1e1e1e"     
TXT_BG   = "#1e1e1e"     
TXT_FG   = "#d4d4d4"     
DIM_FG   = "#4a4a4a"     
LN_BG    = "#2d2d30"     
LN_FG    = "#858585"     
SIDE_BG  = "#252526"     

class CleanCodeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Python Structural Viewer (Final Pro Version)")
        self.root.geometry("1600x950")
        self.root.configure(bg=BG_COLOR)
        
        self.file1_path = None
        self.file2_path = None
        self.lines1 = []
        self.lines2 = []
        self.lexer = PythonLexer()
        
        self.matches_left = []
        self.matches_right = []
        self.idx_left = -1
        self.idx_right = -1
        
        self.sync_locked = tk.BooleanVar(value=True)
        self.syntax_mode = tk.BooleanVar(value=False)
        self.sidebar_visible = tk.BooleanVar(value=True)
        self.hide_structure_var = tk.BooleanVar(value=False) # NEW TOGGLE
        
        self.syntax_filter = tk.StringVar(value="All Objects")
        self.focus_var = tk.StringVar(value="Show All Code")

        # --- TOP CONTROL BAR ---
        control_frame = tk.Frame(root, pady=12, padx=10, bg=BG_COLOR)
        control_frame.pack(side=tk.TOP, fill=tk.X)

        # File Loaders
        tk.Button(control_frame, text="1. Original", command=self.load_file1, bg="#333", fg="white", relief="flat").pack(side=tk.LEFT, padx=5)
        self.lbl_file1 = tk.Label(control_frame, text="...", bg=BG_COLOR, fg="#888", width=15, anchor="w")
        self.lbl_file1.pack(side=tk.LEFT)

        tk.Button(control_frame, text="2. New File", command=self.load_file2, bg="#333", fg="white", relief="flat").pack(side=tk.LEFT, padx=5)
        self.lbl_file2 = tk.Label(control_frame, text="...", bg=BG_COLOR, fg="#888", width=15, anchor="w")
        self.lbl_file2.pack(side=tk.LEFT)

        # Main Action
        tk.Button(control_frame, text="ALIGN & VIEW", command=self.run_analysis, bg="#007acc", fg="white", font=("Segoe UI", 9, "bold"), padx=10).pack(side=tk.LEFT, padx=20)
        
        # Focus Dropdown
        tk.Label(control_frame, text="Focus on:", bg=BG_COLOR, fg="#aaa").pack(side=tk.LEFT, padx=(20, 5))
        self.combo_focus = ttk.Combobox(control_frame, textvariable=self.focus_var, state="readonly", width=45)
        self.combo_focus['values'] = ["Show All Code"]
        self.combo_focus.current(0)
        self.combo_focus.pack(side=tk.LEFT, padx=5)
        self.combo_focus.bind("<<ComboboxSelected>>", lambda e: self.refresh_view())
        
        # Sidebar Toggle Button
        self.btn_sidebar = tk.Button(control_frame, text="▤ Sidebar", command=self.toggle_sidebar, bg="#444", fg="white", relief="flat")
        self.btn_sidebar.pack(side=tk.LEFT, padx=15)

        # Sync Scroll Toggle
        self.chk_sync = ttk.Checkbutton(control_frame, text="Sync Scroll", variable=self.sync_locked)
        self.chk_sync.pack(side=tk.LEFT, padx=20)

        # Right Side
        tk.Label(control_frame, text="Syntax Filter:", bg=BG_COLOR, fg="#aaa").pack(side=tk.RIGHT, padx=5)
        
        self.combo_syntax = ttk.Combobox(control_frame, textvariable=self.syntax_filter, state="readonly", width=18)
        self.combo_syntax['values'] = ("All Objects", "Classes", "Functions", "Attributes", "Variables", "Decorators", "Imports", "Strings/Docstrings")
        self.combo_syntax.current(0)
        self.combo_syntax.pack(side=tk.RIGHT, padx=5)
        self.combo_syntax.bind("<<ComboboxSelected>>", lambda e: self.refresh_view())

        self.chk_syntax = ttk.Checkbutton(control_frame, text="Syntax Mode", variable=self.syntax_mode, command=self.refresh_view)
        self.chk_syntax.pack(side=tk.RIGHT, padx=10)

        # --- MAIN SPLIT CONTAINER ---
        self.main_container = tk.Frame(root, bg=BG_COLOR)
        self.main_container.pack(expand=True, fill=tk.BOTH)

        # --- SIDEBAR ---
        self.sidebar_frame = tk.Frame(self.main_container, bg=SIDE_BG, width=280)
        self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        # Sidebar Header
        sb_header = tk.Frame(self.sidebar_frame, bg=SIDE_BG, pady=5)
        sb_header.pack(fill=tk.X)
        tk.Label(sb_header, text="STRUCTURE MAP", bg=SIDE_BG, fg="#aaa", font=("Segoe UI", 8, "bold")).pack(side=tk.LEFT, padx=5)
        tk.Button(sb_header, text="×", command=self.toggle_sidebar, bg=SIDE_BG, fg="#888", bd=0, font=("Arial", 12)).pack(side=tk.RIGHT, padx=5)

        # NEW CHECKBOX: Hide Classes/Functions
        self.chk_hide_defs = tk.Checkbutton(self.sidebar_frame, text="Hide Classes/Funcs", variable=self.hide_structure_var, 
                                            bg=SIDE_BG, fg="#ffcc00", selectcolor="#444", activebackground=SIDE_BG, activeforeground="#ffcc00",
                                            command=self.run_analysis) # Re-run analysis/refresh view logic
        self.chk_hide_defs.pack(anchor="w", padx=5, pady=(0, 10))

        # Lists
        tk.Label(self.sidebar_frame, text="FILE 1", bg=SIDE_BG, fg="#666", font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=5)
        self.list_struct1 = tk.Listbox(self.sidebar_frame, bg="#1e1e1e", fg="#ddd", bd=0, highlightthickness=0, font=("Consolas", 9), height=15)
        self.list_struct1.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=2)
        self.list_struct1.bind("<<ListboxSelect>>", lambda e: self.on_sidebar_click(1))

        tk.Frame(self.sidebar_frame, height=1, bg="#444").pack(fill=tk.X, pady=5)

        tk.Label(self.sidebar_frame, text="FILE 2", bg=SIDE_BG, fg="#666", font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=5)
        self.list_struct2 = tk.Listbox(self.sidebar_frame, bg="#1e1e1e", fg="#ddd", bd=0, highlightthickness=0, font=("Consolas", 9), height=15)
        self.list_struct2.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=2)
        self.list_struct2.bind("<<ListboxSelect>>", lambda e: self.on_sidebar_click(2))

        # --- TEXT EDITOR AREA ---
        self.text_frame = tk.Frame(self.main_container, bg=BG_COLOR)
        self.text_frame.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)

        self.scrollbar = tk.Scrollbar(self.text_frame, bg="#333", troughcolor="#1e1e1e")
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        font_spec = ("Consolas", 11)

        # Left Panel
        self.ln_left = tk.Text(self.text_frame, width=5, bg=LN_BG, fg=LN_FG, state="disabled", font=font_spec, bd=0)
        self.ln_left.pack(side=tk.LEFT, fill=tk.Y)
        self.text_left = tk.Text(self.text_frame, wrap=tk.NONE, width=65, bg=TXT_BG, fg=TXT_FG, font=font_spec, bd=0, 
                                 insertbackground="white", 
                                 selectbackground="#0078d7", selectforeground="white")
        self.text_left.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)

        # Divider
        tk.Frame(self.text_frame, width=1, bg="#333").pack(side=tk.LEFT, fill=tk.Y)

        # Right Panel
        self.ln_right = tk.Text(self.text_frame, width=5, bg=LN_BG, fg=LN_FG, state="disabled", font=font_spec, bd=0)
        self.ln_right.pack(side=tk.LEFT, fill=tk.Y)
        self.text_right = tk.Text(self.text_frame, wrap=tk.NONE, width=65, bg=TXT_BG, fg=TXT_FG, font=font_spec, bd=0, 
                                  insertbackground="white", 
                                  selectbackground="#0078d7", selectforeground="white")
        self.text_right.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)

        self.widgets = [self.ln_left, self.text_left, self.ln_right, self.text_right]
        
        self.scrollbar.config(command=self.sync_scroll)
        
        for w in [self.text_left, self.ln_left]:
            w.bind("<MouseWheel>", lambda e: self.handle_wheel(e, "left"))
            w.config(yscrollcommand=self.scrollbar.set)
            
        for w in [self.text_right, self.ln_right]:
            w.bind("<MouseWheel>", lambda e: self.handle_wheel(e, "right"))
            w.config(yscrollcommand=self.scrollbar.set)

        for w in [self.text_left, self.text_right]:
            w.bind("<Key>", self.prevent_user_edit)
            w.bind("<<Cut>>", lambda e: "break")
            w.bind("<<Paste>>", lambda e: "break")

        # --- SEARCH BAR ---
        search_frame = tk.Frame(root, bg="#252526", pady=6)
        search_frame.pack(side=tk.BOTTOM, fill=tk.X)
        
        tk.Label(search_frame, text=" Search: ", bg="#252526", fg="#aaa").pack(side=tk.LEFT)
        self.search_entry = tk.Entry(search_frame, bg="#3c3c3c", fg="white", insertbackground="white", width=25, font=("Consolas", 10), relief="flat")
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<Return>", lambda e: self.perform_search())
        self.search_entry.bind("<KeyRelease>", self.check_search_clear) 

        tk.Button(search_frame, text="Find", command=self.perform_search, bg="#007acc", fg="white", relief="flat", padx=10).pack(side=tk.LEFT, padx=5)

        tk.Frame(search_frame, width=30, bg="#252526").pack(side=tk.LEFT)
        tk.Label(search_frame, text="Left:", bg="#252526", fg="#666").pack(side=tk.LEFT)
        tk.Button(search_frame, text="<", command=lambda: self.nav_search("left", -1), bg="#333", fg="white", bd=0, width=3).pack(side=tk.LEFT, padx=1)
        tk.Button(search_frame, text=">", command=lambda: self.nav_search("left", 1), bg="#333", fg="white", bd=0, width=3).pack(side=tk.LEFT, padx=1)
        
        tk.Label(search_frame, text="Right:", bg="#252526", fg="#666").pack(side=tk.LEFT, padx=(10,0))
        tk.Button(search_frame, text="<", command=lambda: self.nav_search("right", -1), bg="#333", fg="white", bd=0, width=3).pack(side=tk.LEFT, padx=1)
        tk.Button(search_frame, text=">", command=lambda: self.nav_search("right", 1), bg="#333", fg="white", bd=0, width=3).pack(side=tk.LEFT, padx=1)

        self.setup_tags()

    def setup_tags(self):
        for w in [self.text_left, self.text_right]:
            w.tag_config("normal", background=TXT_BG, foreground=TXT_FG)
            w.tag_config("dimmed", background=TXT_BG, foreground=DIM_FG)
            w.tag_config("padding", background="#151515")
            w.tag_config("header", background="#223b54", foreground="#add6ff", font=("Segoe UI", 9, "bold"))
            
            w.tag_config("learn_class", foreground="#00ffff", font=("Consolas", 11, "bold"))
            w.tag_config("learn_func", foreground="#ff00ff", font=("Consolas", 11, "bold"))
            w.tag_config("learn_attr", foreground="#ffa500", font=("Consolas", 11, "bold"))
            w.tag_config("learn_var", foreground="#00ff00", font=("Consolas", 11, "bold"))
            w.tag_config("learn_deco", foreground="#ff007f", font=("Consolas", 11, "bold"))
            w.tag_config("learn_imp", foreground="#ccffcc", font=("Consolas", 11, "bold"))
            w.tag_config("learn_str", foreground="#e6db74")

            w.tag_config("search_highlight", background="#ffee00", foreground="black")

            w.tag_config("Token.Keyword", foreground="#569cd6")
            w.tag_config("Token.Name.Function", foreground="#dcdcaa")
            w.tag_config("Token.Name.Class", foreground="#4ec9b0")
            w.tag_config("Token.Literal.String", foreground="#ce9178")
            w.tag_config("Token.Comment", foreground="#6a9955", font=("Consolas", 11, "italic"))
            w.tag_config("Token.Text", foreground=TXT_FG)

    def toggle_sidebar(self):
        if self.sidebar_visible.get():
            self.sidebar_frame.pack_forget()
            self.sidebar_visible.set(False)
        else:
            self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y, before=self.text_frame)
            self.sidebar_visible.set(True)

    def populate_sidebar(self, struct1, struct2):
        self.list_struct1.delete(0, tk.END)
        self.list_struct2.delete(0, tk.END)

        hide = self.hide_structure_var.get()
        keys1 = set(struct1.keys())
        keys2 = set(struct2.keys())
        
        for k in sorted(keys1):
            if hide:
                if k not in ['__IMPORTS__', '__MAIN__']: continue
            else:
                if k in ['__IMPORTS__', '__MAIN__']: continue
            
            color = "#ff6666" if k not in keys2 else "#dddddd"
            self.list_struct1.insert(tk.END, k)
            self.list_struct1.itemconfig(tk.END, {'fg': color})

        for k in sorted(keys2):
            if hide:
                if k not in ['__IMPORTS__', '__MAIN__']: continue
            else:
                if k in ['__IMPORTS__', '__MAIN__']: continue
                
            color = "#66ff66" if k not in keys1 else "#dddddd"
            self.list_struct2.insert(tk.END, k)
            self.list_struct2.itemconfig(tk.END, {'fg': color})

    def on_sidebar_click(self, file_num):
        lst = self.list_struct1 if file_num == 1 else self.list_struct2
        sel = lst.curselection()
        if not sel: return
        target = lst.get(sel[0])
        
        all_vals = self.combo_focus['values']
        for v in all_vals:
            if v.endswith(f": {target}"):
                self.focus_var.set(v)
                self.refresh_view()
                return

    def sync_scroll(self, *args):
        for w in self.widgets: w.yview(*args)

    def handle_wheel(self, event, side):
        delta = int(-1 * (event.delta / 120))
        if self.sync_locked.get():
            for w in self.widgets: w.yview_scroll(delta, "units")
        else:
            if side == "left":
                self.text_left.yview_scroll(delta, "units")
                self.ln_left.yview_scroll(delta, "units")
            else:
                self.text_right.yview_scroll(delta, "units")
                self.ln_right.yview_scroll(delta, "units")
        return "break"

    def prevent_user_edit(self, event):
        if (event.state & 0x0004) or (event.state & 0x0008): 
            if event.keysym.lower() in ['c', 'a']: return None 
        if event.keysym in ['Up', 'Down', 'Left', 'Right', 'Home', 'End', 'Next', 'Prior']: return None
        return "break"

    def load_file1(self):
        path = filedialog.askopenfilename()
        if path:
            self.file1_path = path
            self.lbl_file1.config(text=path.split("/")[-1])

    def load_file2(self):
        path = filedialog.askopenfilename()
        if path:
            self.file2_path = path
            self.lbl_file2.config(text=path.split("/")[-1])

    def run_analysis(self):
        if not self.file1_path or not self.file2_path: return
        with open(self.file1_path, 'r', encoding='utf-8') as f: self.lines1 = f.readlines()
        with open(self.file2_path, 'r', encoding='utf-8') as f: self.lines2 = f.readlines()
        
        struct1 = self.parse_structure(self.lines1)
        struct2 = self.parse_structure(self.lines2)

        if struct1 and struct2:
            items = []
            for k, v in struct1.items():
                if k not in ['__IMPORTS__', '__MAIN__']:
                    label = f"{v['type']}: {k}" 
                    items.append(label)
            for k, v in struct2.items():
                if k not in ['__IMPORTS__', '__MAIN__'] and k not in struct1:
                    label = f"{v['type']}: {k}"
                    items.append(label)

            items = sorted(list(set(items)))
            max_len = max([len(x) for x in items]) if items else 20
            self.combo_focus.config(width=min(max_len + 5, 80))
            self.combo_focus['values'] = ["Show All Code"] + items
            
            # If we were focusing on something that still exists, keep it
            # else reset
            if self.focus_var.get() not in self.combo_focus['values']:
                self.combo_focus.current(0)

            self.populate_sidebar(struct1, struct2)
            
        self.refresh_view()

    def refresh_view(self):
        if not self.lines1: return
        current_scroll = self.text_left.yview()[0]

        for w in [self.text_left, self.text_right, self.ln_left, self.ln_right]:
            w.config(state="normal")
            w.delete(1.0, tk.END)

        if self.syntax_mode.get():
            self.render_syntax_focus(self.lines1, self.text_left, self.ln_left)
            self.render_syntax_focus(self.lines2, self.text_right, self.ln_right)
        else:
            self.render_structural(self.lines1, self.lines2)
            
        if self.search_entry.get(): self.perform_search()

        for w in self.widgets:
            w.yview_moveto(current_scroll)

    def render_structural(self, lines1, lines2):
        struct1 = self.parse_structure(lines1)
        struct2 = self.parse_structure(lines2)
        if not struct1 or not struct2: return 

        keys = sorted(set(struct1.keys()) | set(struct2.keys()))
        order = []
        if '__IMPORTS__' in keys: order.append('__IMPORTS__')
        remaining = sorted([k for k in keys if k not in ['__IMPORTS__', '__MAIN__']])
        order.extend(remaining)
        if '__MAIN__' in keys: order.append('__MAIN__')

        focus_selection = self.focus_var.get()
        hide_defs = self.hide_structure_var.get()
        
        for key in order:
            b1 = struct1.get(key)
            b2 = struct2.get(key)
            name = b1['name'] if b1 else b2['name']
            kind = b1['type'] if b1 else b2['type']
            
            # Filter Logic: Hide Classes/Funcs
            if hide_defs:
                if key not in ['__IMPORTS__', '__MAIN__']:
                    continue
            
            # Filter Logic: Focus Dropdown
            # If we are strictly filtering for Leftovers, we ignore focus unless it is "Show All"
            if not hide_defs and focus_selection != "Show All Code":
                label = f"{kind}: {key}"
                if label != focus_selection: continue
            elif not hide_defs:
                # Show All Logic (skip nested)
                p1 = b1['parent'] if b1 else None
                p2 = b2['parent'] if b2 else None
                if p1 or p2: continue

            self.text_left.insert(tk.END, f" {kind}: {name} \n", "header")
            self.ln_left.insert(tk.END, "\n")
            self.text_right.insert(tk.END, f" {kind}: {name} \n", "header")
            self.ln_right.insert(tk.END, "\n")
            
            l1_data = b1['lines'] if b1 else []
            l2_data = b2['lines'] if b2 else []
            raw1 = [x[1] for x in l1_data]
            raw2 = [x[1] for x in l2_data]
            
            matcher = difflib.SequenceMatcher(None, raw1, raw2)
            c1 = l1_data[0][0] if l1_data else 0
            c2 = l2_data[0][0] if l2_data else 0
            
            for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                chunk1 = raw1[i1:i2]
                chunk2 = raw2[j1:j2]
                height = max(len(chunk1), len(chunk2))

                for k in range(height):
                    if k < len(chunk1):
                        self.ln_left.insert(tk.END, f"{c1}\n")
                        self.insert_highlighted(self.text_left, chunk1[k].rstrip('\n'), "normal")
                        c1 += 1
                    else:
                        self.ln_left.insert(tk.END, "\n")
                        self.text_left.insert(tk.END, "\n", "padding")
                    if k < len(chunk2):
                        self.ln_right.insert(tk.END, f"{c2}\n")
                        self.insert_highlighted(self.text_right, chunk2[k].rstrip('\n'), "normal")
                        c2 += 1
                    else:
                        self.ln_right.insert(tk.END, "\n")
                        self.text_right.insert(tk.END, "\n", "padding")

            self.text_left.insert(tk.END, "\n", "normal")
            self.ln_left.insert(tk.END, "\n")
            self.text_right.insert(tk.END, "\n", "normal")
            self.ln_right.insert(tk.END, "\n")

    def render_syntax_focus(self, lines, widget, ln_widget):
        full_text = "".join(lines)
        for i, line in enumerate(lines):
            ln_widget.insert(tk.END, f"{i+1}\n")
            widget.insert(tk.END, line.rstrip('\n'), "dimmed")
            widget.insert(tk.END, "\n", "dimmed")

        try:
            tree = ast.parse(full_text)
        except SyntaxError:
            return

        ftype = self.syntax_filter.get()

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and ftype in ["All Objects", "Classes"]:
                self.highlight_token(widget, node.lineno, node.name, "learn_class")
                if ftype in ["All Objects", "Decorators"]:
                    self.highlight_decorators(widget, node, "learn_deco")

            elif isinstance(node, ast.FunctionDef) and ftype in ["All Objects", "Functions"]:
                self.highlight_token(widget, node.lineno, node.name, "learn_func")
                if ftype in ["All Objects", "Decorators"]:
                    self.highlight_decorators(widget, node, "learn_deco")
            
            elif isinstance(node, ast.Attribute) and ftype in ["All Objects", "Attributes"]:
                if hasattr(node, 'end_lineno'):
                    end_idx = f"{node.end_lineno}.{node.end_col_offset}"
                    start_idx = f"{end_idx}-{len(node.attr)}c"
                    widget.tag_add("learn_attr", start_idx, end_idx)
                    widget.tag_raise("learn_attr")

            elif isinstance(node, ast.Name) and ftype in ["All Objects", "Variables"]:
                if not isinstance(node.ctx, ast.Load):
                    if hasattr(node, 'end_lineno'):
                        start = f"{node.lineno}.{node.col_offset}"
                        end = f"{node.end_lineno}.{node.end_col_offset}"
                        widget.tag_add("learn_var", start, end)
                        widget.tag_raise("learn_var")

            elif isinstance(node, (ast.Import, ast.ImportFrom)) and ftype in ["All Objects", "Imports"]:
                for alias in node.names:
                    self.highlight_token(widget, node.lineno, alias.name, "learn_imp")

            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and ftype in ["All Objects", "Strings/Docstrings"]:
                if hasattr(node, 'end_lineno'):
                    start = f"{node.lineno}.{node.col_offset}"
                    end = f"{node.end_lineno}.{node.end_col_offset}"
                    widget.tag_add("learn_str", start, end)
                    widget.tag_raise("learn_str")

    def highlight_decorators(self, widget, node, tag):
        for dec in node.decorator_list:
            if hasattr(dec, 'lineno'):
                line_start = f"{dec.lineno}.0"
                line_end = f"{dec.lineno}.end"
                widget.tag_add(tag, line_start, line_end)
                widget.tag_raise(tag)

    def highlight_token(self, widget, lineno, text, tag):
        start = f"{lineno}.0"
        end_line = f"{lineno}.end"
        pos = widget.search(text, start, stopindex=end_line)
        if pos:
            end = f"{pos}+{len(text)}c"
            widget.tag_add(tag, pos, end)
            widget.tag_raise(tag)

    def insert_highlighted(self, widget, code, bg_tag):
        if not code:
            widget.insert(tk.END, "\n", bg_tag)
            return
        tokens = lex(code, self.lexer)
        for ttype, val in tokens:
            tag = str(ttype)
            if ttype in Token.Keyword: tag = "Token.Keyword"
            elif ttype in Token.Name.Function: tag = "Token.Name.Function"
            elif ttype in Token.Name.Class: tag = "Token.Name.Class"
            elif ttype in Token.Literal.String: tag = "Token.Literal.String"
            elif ttype in Token.Comment: tag = "Token.Comment"
            widget.insert(tk.END, val, (bg_tag, tag))
        widget.insert(tk.END, "\n", bg_tag)

    def check_search_clear(self, event):
        if not self.search_entry.get():
            self.text_left.tag_remove("search_highlight", "1.0", tk.END)
            self.text_right.tag_remove("search_highlight", "1.0", tk.END)

    def perform_search(self):
        query = self.search_entry.get()
        if not query: return
        self.text_left.tag_remove("search_highlight", "1.0", tk.END)
        self.text_right.tag_remove("search_highlight", "1.0", tk.END)
        self.matches_left = []
        self.matches_right = []
        
        def run(w, lst):
            start = "1.0"
            while True:
                pos = w.search(query, start, stopindex=tk.END, nocase=True)
                if not pos: break
                end = f"{pos}+{len(query)}c"
                w.tag_add("search_highlight", pos, end)
                lst.append(pos)
                start = end
        run(self.text_left, self.matches_left)
        run(self.text_right, self.matches_right)

    def nav_search(self, side, d):
        if side=="left" and self.matches_left:
            self.idx_left = (self.idx_left + d) % len(self.matches_left)
            self.text_left.see(self.matches_left[self.idx_left])
        elif side=="right" and self.matches_right:
            self.idx_right = (self.idx_right + d) % len(self.matches_right)
            self.text_right.see(self.matches_right[self.idx_right])

    def parse_structure(self, lines):
        src = "".join(lines)
        try: tree = ast.parse(src)
        except: return None
        blocks = {}
        cov = set()
        
        imps = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        if imps:
            il = []
            for n in imps:
                end = getattr(n, 'end_lineno', n.lineno)
                for i in range(n.lineno, end+1): il.append((i, lines[i-1])); cov.add(i)
            blocks['__IMPORTS__'] = {'type':'Group','name':'Imports','lines':sorted(il, key=lambda x:x[0]), 'parent':None}

        def visit(node, parent_name=None):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.ClassDef)):
                    full_name = f"{parent_name}.{child.name}" if parent_name else child.name
                    end = getattr(child, 'end_lineno', child.lineno)
                    bl = []
                    for i in range(child.lineno, end+1):
                        bl.append((i, lines[i-1]))
                        cov.add(i)
                    k = "Class" if isinstance(child, ast.ClassDef) else "Function"
                    blocks[full_name] = {'type':k,'name':full_name,'lines':bl, 'parent':parent_name}
                    visit(child, full_name)
        visit(tree)

        ml = []
        for i in range(1, len(lines)+1):
            if i not in cov: ml.append((i, lines[i-1]))
        if ml: blocks['__MAIN__'] = {'type':'Script','name':'Main Body','lines':ml, 'parent':None}
        return blocks

if __name__ == "__main__":
    root = tk.Tk()
    app = CleanCodeApp(root)
    root.mainloop()
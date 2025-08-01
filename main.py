import json
import os
import shutil
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

BACKUP_SUFFIX = ".bak"

class VentoyEditor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Editor de ventoy.json (Tkinter)")
        self.geometry("900x500")
        self.json_path = None
        self.data = {}
        self.current_entry = None
        self.icon_image = None

        self._build_file_selector()

    def _build_file_selector(self):
        frame = ttk.Frame(self, padding=30)
        frame.pack(expand=True)
        ttk.Label(frame, text="Seleccione el archivo ventoy.json a editar:").pack(pady=10)
        ttk.Button(frame, text="Buscar archivo...", command=self._select_json_file).pack()
        self.file_selector_frame = frame

    def _select_json_file(self):
        file_path = filedialog.askopenfilename(
            title="Seleccionar ventoy.json",
            filetypes=[("Archivos JSON", "*.json")],
            initialdir="."
        )
        if file_path:
            self.json_path = file_path
            try:
                self._load_json()
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo cargar el archivo: {e}")
                return
            self.file_selector_frame.destroy()
            self._build_ui()
            self._populate_tree()

    def _load_json(self):
        if not os.path.exists(self.json_path):
            messagebox.showerror("Error", f"No se encuentra {self.json_path}")
            sys.exit(1)
        with open(self.json_path, "r", encoding="utf-8") as f:
            self.data = json.load(f)
        self.data.setdefault("menu_alias", [])

    def _build_ui(self):
        paned = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Izquierda: árbol
        left_frame = ttk.Frame(paned, padding=5)
        paned.add(left_frame, weight=1)

        self.tree = ttk.Treeview(left_frame, columns=("title",), show="tree")
        self.tree.heading("#0", text="Título")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.tree.pack(fill=tk.BOTH, expand=True, side=tk.TOP)

        # Botones de añadir / eliminar
        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=4)
        ttk.Button(btn_frame, text="Añadir entrada", command=self.add_entry).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Eliminar seleccionada", command=self.delete_entry).pack(side=tk.LEFT, padx=2)

        # Derecha: formulario
        right = ttk.Frame(paned, padding=10)
        paned.add(right, weight=2)

        form = ttk.Frame(right)
        form.pack(fill=tk.BOTH, expand=True)

        # Título (editable)
        ttk.Label(form, text="Título:").grid(row=0, column=0, sticky="e", pady=2)
        self.title_var = tk.StringVar()
        self.title_entry = ttk.Entry(form, textvariable=self.title_var, width=40)
        self.title_entry.grid(row=0, column=1, sticky="w", pady=2, padx=4)

        # Path
        ttk.Label(form, text="Path:").grid(row=1, column=0, sticky="e", pady=2)
        self.path_var = tk.StringVar()
        self.path_entry = ttk.Entry(form, textvariable=self.path_var, width=50)
        self.path_entry.grid(row=1, column=1, sticky="w", pady=2, padx=4)
        ttk.Button(form, text="Buscar...", command=self.browse_path).grid(row=1, column=2, padx=4)

        # Hint
        ttk.Label(form, text="Hint:").grid(row=2, column=0, sticky="e", pady=2)
        self.hint_var = tk.StringVar()
        self.hint_entry = ttk.Entry(form, textvariable=self.hint_var, width=50)
        self.hint_entry.grid(row=2, column=1, sticky="w", pady=2, padx=4)

        # Icono
        ttk.Label(form, text="Icono (ruta):").grid(row=3, column=0, sticky="e", pady=2)
        self.image_var = tk.StringVar()
        self.image_entry = ttk.Entry(form, textvariable=self.image_var, width=50)
        self.image_entry.grid(row=3, column=1, sticky="w", pady=2, padx=4)
        ttk.Button(form, text="Elegir...", command=self.choose_icon).grid(row=3, column=2, padx=4)

        # Previsualización
        ttk.Label(form, text="Previsualización:").grid(row=4, column=0, sticky="ne", pady=6)
        self.preview_label = ttk.Label(form, text="(sin imagen)", relief="solid", width=18, anchor="center")
        self.preview_label.grid(row=4, column=1, sticky="w", pady=6, padx=4)

        # Guardar
        self.save_btn = ttk.Button(right, text="Guardar cambios en JSON", command=self.save_changes)
        self.save_btn.pack(side=tk.BOTTOM, fill=tk.X, pady=6)

        # Ajustes de grid
        for i in range(4):
            form.grid_rowconfigure(i, weight=0)
        form.grid_columnconfigure(1, weight=1)

    def _populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        menu = self.data.get("menu_alias", [])
        for idx, entry in enumerate(menu):
            title = entry.get("alias", f"<sin alias {idx}>")
            self.tree.insert("", "end", iid=str(idx), text=title, values=(title,))

    def get_icon_class(self, alias):
        # Relaciona alias con dir por coincidencia de nombre
        alias_lower = alias.lower()
        for entry in self.data.get("menu_class", []):
            # Si el alias contiene parte del dir o viceversa
            dir_name = os.path.basename(entry.get("dir", "")).replace("_", " ").lower()
            if dir_name and dir_name in alias_lower:
                return entry.get("class")
        return None

    def on_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        try:
            entry = self.data["menu_alias"][idx]
        except (IndexError, KeyError):
            return
        self.current_entry = entry
        self.title_var.set(entry.get("alias", ""))
        # Path: usa 'dir' si existe, si no, usa 'image'
        self.path_var.set(entry.get("dir", entry.get("image", "")))

        # Hint: busca en menu_tip["tips"] el que coincida con el dir
        hint = ""
        dir_path = entry.get("dir", entry.get("image", ""))
        for tip_entry in self.data.get("menu_tip", {}).get("tips", []):
            if tip_entry.get("dir") == dir_path:
                hint = tip_entry.get("tip", "")
                break
        self.hint_var.set(hint)

        # Icono
        icon_class = self.get_icon_class(entry.get("alias", ""))
        self.image_var.set(icon_class if icon_class else "")
        self._update_preview(icon_class if icon_class else "")

    def browse_path(self):
        base_dir = os.path.abspath(os.path.dirname(self.json_path))
        drive = os.path.splitdrive(base_dir)[0]
        root_dir = drive + os.sep if drive else os.path.abspath(os.sep)

        def listar_validos(parent):
            items = []
            # Archivos y directorios a ignorar
            IGNORED_FILES = {
                'autorun.ico',
                'autorun.inf',
                'cdusb.y',
                'medicatfiles.md5',
                'start.exe'
            }
            IGNORED_DIRS = {
                'ventoy',
                '$recycle.bin',
            }
            try:
                for name in sorted(os.listdir(parent)):
                    if name.lower() in IGNORED_FILES or name.startswith('.'):
                        continue
                    if name.lower() in IGNORED_DIRS:
                        continue
                        
                    full_path = os.path.join(parent, name)
                    if os.path.isdir(full_path):
                        if os.path.exists(os.path.join(full_path, ".ventoyignore")):
                            continue
                        # Añadir el directorio actual
                        rel_path = os.path.relpath(full_path, root_dir).replace("\\", "/")
                        items.append(("/" + rel_path, full_path, True))
                        # Buscar en sus subdirectorios
                        sub_items = listar_validos(full_path)
                        items.extend(sub_items)
                    else:
                        # Añadir el archivo
                        rel_path = os.path.relpath(full_path, root_dir).replace("\\", "/")
                        items.append(("/" + rel_path, full_path, False))
            except Exception:
                pass
            return items

        def seleccionar_recursivo():
            win = tk.Toplevel(self)
            win.title("Seleccionar archivo o directorio")
            win.state('zoomed')

            items = listar_validos(root_dir)
            listbox = tk.Listbox(win, selectmode=tk.SINGLE, font=("Consolas", 12))
            
            for rel_path, _, _ in items:
                listbox.insert(tk.END, rel_path)

            listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            def on_select(event=None):
                idx = listbox.curselection()
                if not idx:
                    return
                path = listbox.get(idx[0])
                self.path_var.set(path)
                win.destroy()

            listbox.bind("<Double-1>", on_select)
            ttk.Button(win, text="Seleccionar", command=on_select).pack(pady=10)
            ttk.Button(win, text="Cancelar", command=win.destroy).pack(pady=5)

        seleccionar_recursivo()

    def choose_icon(self):
        file_path = filedialog.askopenfilename(
            title="Seleccionar icono", 
            filetypes=[("Imágenes PNG", "*.png")]
        )
        if file_path:
            # Obtener solo el nombre base sin extensión
            icon_name = os.path.splitext(os.path.basename(file_path))[0]
            self.image_var.set(icon_name)
            self._update_preview(icon_name)

    def _update_preview(self, icon_class):
        if not icon_class:
            self.preview_label.configure(text="No hay imagen", image="")
            return
        icons_dir = os.path.join(os.path.dirname(self.json_path), "theme", "uefi", "icons")
        img_path = os.path.join(icons_dir, f"{icon_class}.png")
        if not os.path.exists(img_path):
            self.preview_label.configure(text="No hay imagen", image="")
            return
        try:
            img = Image.open(img_path)
            img.thumbnail((128, 128), Image.Resampling.LANCZOS)
            self.icon_image = ImageTk.PhotoImage(img)
            self.preview_label.configure(image=self.icon_image, text="")
        except Exception:
            self.preview_label.configure(text="Error al cargar", image="")

    def save_changes(self):
        if not self.current_entry:
            return
        # Actualiza alias y path en menu_alias
        new_alias = self.title_var.get()
        new_path = self.path_var.get()
        self.current_entry["alias"] = new_alias
        self.current_entry["dir"] = new_path

        # Actualiza o crea entrada en menu_class
        icon_name = self.image_var.get()
        if new_path and icon_name:  # Solo si hay path y nombre de icono
            # Buscar si ya existe una entrada para este dir
            found = False
            for class_entry in self.data.setdefault("menu_class", []):
                if class_entry.get("dir") == new_path:
                    class_entry["class"] = icon_name
                    found = True
                    break
            
            # Si no existe, crear nueva entrada en menu_class
            if not found:
                self.data["menu_class"].append({
                    "dir": new_path,
                    "class": icon_name
                })

        # Actualiza hint en menu_tip["tips"]
        hint = self.hint_var.get()
        if new_path and hint:  # Solo si hay path y hint
            tip_list = self.data.setdefault("menu_tip", {}).setdefault("tips", [])
            found = False
            for tip_entry in tip_list:
                if tip_entry.get("dir") == new_path:
                    tip_entry["tip"] = hint
                    found = True
                    break
            if not found:
                tip_list.append({"dir": new_path, "tip": hint})

        # Refresca el árbol
        self._populate_tree()
        idx = self.data["menu_alias"].index(self.current_entry)
        self.tree.selection_set(str(idx))
        self.tree.see(str(idx))

        # Guarda el JSON
        try:
            backup_path = self.json_path + BACKUP_SUFFIX
            shutil.copy2(self.json_path, backup_path)
            with open(self.json_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=4, ensure_ascii=False)
            messagebox.showinfo("Guardado", "Cambios guardados en el archivo ventoy.json.\nSe ha creado una copia de seguridad.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar el archivo:\n{e}")

    def add_entry(self):
        # Crear entrada nueva básica para menu_alias
        new_alias = {
            "alias": "Nueva entrada",
            "dir": "",
        }
        self.data.setdefault("menu_alias", []).append(new_alias)
        
        # Crear entrada correspondiente en menu_class
        new_class = {
            "dir": new_alias["dir"],
            "class": ""  # Se actualizará cuando se guarden los cambios
        }
        self.data.setdefault("menu_class", []).append(new_class)
        
        self._populate_tree()
        # Seleccionar la nueva entrada
        idx = len(self.data["menu_alias"]) - 1
        self.tree.selection_set(str(idx))
        self.on_select(None)
        # Enfoca el campo título para editarlo
        self.title_entry.focus_set()
        self.title_entry.selection_range(0, tk.END)

    def delete_entry(self):
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if messagebox.askyesno("Confirmar", f"¿Eliminar la entrada '{self.data['menu_alias'][idx].get('alias','')}'?"):
            del self.data["menu_alias"][idx]
            self._populate_tree()
            # Limpiar formulario
            self.current_entry = None
            self.title_var.set("")
            self.path_var.set("")
            self.hint_var.set("")
            self.image_var.set("")
            self._update_preview("")

def main():
    app = VentoyEditor()
    app.mainloop()

if __name__ == "__main__":
    main()

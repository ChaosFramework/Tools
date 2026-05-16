bl_info = {
    "name": "Import ChaosMesh",
    "author": "InsanityCode",
    "version": (1, 1),
    "blender": (5, 1, 0),
    "location": "File > Import > ChaosMesh (.gmdl)",
    "description": "Import mesh files for ChaosFramework.Shapes",
    "category": "Import-Export",
}

import bpy
from bpy_extras.io_utils import ImportHelper
from bpy.props import StringProperty
from bpy.types import Operator
import struct
import os


class ImportGmdl(Operator, ImportHelper):
    bl_idname = "import_mesh.chaos_mesh"
    bl_label = "Import Gmdl"
    filename_ext: StringProperty(default=".gmdl")
    filter_glob: StringProperty(default="*.gmdl", options={'HIDDEN'})

    def execute(self, context):
        try:
            with open(self.filepath, "rb") as f:
                data = f.read()
        except Exception as e:
            self.report({'ERROR'}, f"Could not read file: {e}")
            return {'CANCELLED'}

        read_cursor = 0
        def read(fmt):
            nonlocal read_cursor
            size = struct.calcsize(fmt)
            if read_cursor + size > len(data):
                raise EOFError("Unexpected end of file")
            val = struct.unpack_from(fmt, data, read_cursor)
            read_cursor += size
            return val if len(val) > 1 else val[0]

        # header
        try:
            gmdl = data[0:4].decode('ascii', errors='replace')
            read_cursor = 4
        except Exception:
            self.report({'ERROR'}, "Failed to read file format")
            return {'CANCELLED'}

        if gmdl != "gmdl":
            self.report({'ERROR'}, f"Bad format: {gmdl}")
            return {'CANCELLED'}

        try:
            flags = read('<B')
            tex_pairs = read('<B')
            face_count = read('<i')
            vert_count = read('<i')
        except EOFError:
            self.report({'ERROR'}, "Unexpected EOF while reading buffer size")
            return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"Buffer size parse error: {e}")
            return {'CANCELLED'}

        if face_count < 0 or vert_count < 0 or tex_pairs < 0:
            self.report({'ERROR'}, "Invalid buffer size")
            return {'CANCELLED'}

        verts = []
        vert_normals = []
        vert_uvs = [ [] for _ in range(tex_pairs) ]

        try:
            for vi in range(vert_count):
                x = read('<f')
                y = read('<f')
                z = read('<f')
                verts.append((x, z, y))
                nx = read('<f')
                ny = read('<f')
                nz = read('<f')
                vert_normals.append((nx, nz, ny))
                for t in range(tex_pairs):
                    u = read('<f')
                    v = read('<f')
                    vert_uvs[t].append((u, -v))
        except EOFError:
            self.report({'ERROR'}, "Unexpected EOF while reading vertex buffer")
            return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"Vertex parse error: {e}")
            return {'CANCELLED'}

        faces = []
        try:
            for fi in range(face_count):
                nv = read('<I')
                indices = []
                for _ in range(nv):
                    idx = read('<I')
                    if idx >= vert_count:
                        self.report({'ERROR'}, f"Index {idx} out of range (face {fi})")
                        return {'CANCELLED'}
                    indices.append(idx)
                faces.append(tuple(indices))
        except EOFError:
            self.report({'ERROR'}, "Unexpected EOF while reading index buffer")
            return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, f"Face parse error: {e}")
            return {'CANCELLED'}

        # Create mesh
        mesh_name = os.path.splitext(os.path.basename(self.filepath))[0]
        mesh = bpy.data.meshes.new(mesh_name)
        mesh.from_pydata(verts, [], faces)
        mesh.update(calc_edges=True)

        # Map per-vertex normals to loops
        try:
            mesh.use_auto_smooth = True
            loop_normals = [None] * len(mesh.loops)
            for i, loop in enumerate(mesh.loops):
                v_idx = loop.vertex_index
                loop_normals[i] = vert_normals[v_idx]
            mesh.normals_split_custom_set(loop_normals)
            mesh.validate(clean_customdata=False)
            mesh.update()
        except Exception:
            pass # failed normals, continue anyways

        # Create UV layers and map per-vertex UVs to loops
        try:
            for layer_idx in range(tex_pairs):
                layer_name = f"UV{layer_idx}"
                uv_layer = mesh.uv_layers.new(name=layer_name)
                luv = uv_layer.data
                for loop_idx, loop in enumerate(mesh.loops):
                    v_idx = loop.vertex_index
                    u, v = vert_uvs[layer_idx][v_idx]
                    luv[loop_idx].uv = (u, v)
        except Exception:
            pass # failed UVs, continue anyways

        for p in mesh.polygons:
            p.use_smooth = True

        # Create object and link
        obj = bpy.data.objects.new(mesh_name, mesh)
        collection = context.collection if context.collection else bpy.context.scene.collection
        collection.objects.link(obj)
        context.view_layer.objects.active = obj
        obj.select_set(True)

        return {'FINISHED'}


def menu_func_import(self, context):
    self.layout.operator(ImportGmdl.bl_idname, text="ChaosMesh (.gmdl)")


def register():
    bpy.utils.register_class(ImportGmdl)
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import)


def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import)
    bpy.utils.unregister_class(ImportGmdl)


if __name__ == "__main__":
    register()

bl_info = {
    "name": "Render Skybox",
    "author": "InsanityCode",
    "version": (1, 1),
    "blender": (5, 1, 0),
    "location": "Render > Skybox",
    "description": "Render the six faces of a skybox.",
    "category": "Render",
}

import bpy, os, math
from mathutils import Vector, Matrix

from bpy.props import IntProperty, StringProperty, EnumProperty

imageFormats = {
    "PNG": "png",
    "JPEG": "jpeg",
    "WEBP": "webp",
    "BMP": "bmp"
}

def get_image_format_items(self, context):
    items = []
    enum_items = bpy.types.ImageFormatSettings.bl_rna.properties['file_format'].enum_items
    for it in enum_items:
        if it.identifier in imageFormats:
            items.append((it.identifier, it.name, it.description))
    return items

class RenderSkybox(bpy.types.Operator):
    bl_idname = "render.skybox"
    bl_label = "Render Skybox"
    bl_options = {'PRESET'}

    resolution: IntProperty(
        name = 'resolution',
        description = 'The width and height of the individual faces.',
        default = 2048,
        min = 64
    )

    directory: StringProperty(
        name="Output Directory",
        description="Directory to save the skybox faces.",
        default="sky",
        subtype='DIR_PATH'
    )

    format: EnumProperty(
        name="Output Texture Format",
        description="The image format to save the skybox faces in.",
        items=get_image_format_items
    )

    def execute(self, context):

        # output
        out_dir = bpy.path.abspath(self.directory)
        os.makedirs(out_dir, exist_ok=True)

        # scene config
        scene = bpy.context.scene
        prev_resx = scene.render.resolution_x
        prev_resy = scene.render.resolution_y
        prev_ffmt = scene.render.image_settings.file_format
        scene.render.resolution_x = self.resolution
        scene.render.resolution_y = self.resolution
        scene.render.image_settings.file_format = self.format

        # create temporary camera
        sky_cam_data = bpy.data.cameras.new("Camera.Sky.Tmp.Data")
        sky_cam_data.type = 'PERSP'
        sky_cam_data.angle = math.pi / 2.0
        sky_cam = bpy.data.objects.new("Camera.Sky.Tmp", sky_cam_data)
        scene.collection.objects.link(sky_cam)

        prev_cam = scene.camera
        scene.camera = sky_cam
        sky_cam.location = (0.0, 0.0, 0.0)

        faces = [
            ("posx", Vector(( 1,  0,  0)), Vector((0,  0, 1))),
            ("negx", Vector((-1,  0,  0)), Vector((0,  0, 1))),
            ("posy", Vector(( 0,  1,  0)), Vector((0,  0, 1))),
            ("negy", Vector(( 0, -1,  0)), Vector((0,  0, 1))),
            ("posz", Vector(( 0,  0,  1)), Vector((0, -1, 0))),
            ("negz", Vector(( 0,  0, -1)), Vector((0,  1, 0))),
        ]

        ext = imageFormats.get(self.format, "")
        try:
            # render
            for name, dir, up in faces:
                right = up.cross(dir)

                cam_rot = Matrix((-right, up, -dir)).transposed()
                sky_cam.matrix_world = Matrix.Translation(sky_cam.location) @ cam_rot.to_4x4()

                scene.render.filepath = os.path.join(out_dir, f"{name}.{ext}")
                bpy.ops.render.render(write_still=True)
        finally:
            # cleanup
            scene.camera = prev_cam
            scene.render.resolution_x = prev_resx
            scene.render.resolution_y = prev_resy
            scene.render.image_settings.file_format = prev_ffmt
            bpy.data.objects.remove(sky_cam, do_unlink=True)
            if sky_cam_data.users == 0:
                bpy.data.cameras.remove(sky_cam_data)

        return {'FINISHED'}

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}


    def draw(self, context):
        layout = self.layout
        layout.prop(self, "resolution")
        layout.prop(self, "format")


def menu_func(self, context):
    self.layout.operator(RenderSkybox.bl_idname, text = "Render Skybox")


def register():
    bpy.utils.register_class(RenderSkybox)
    bpy.types.TOPBAR_MT_render.append(menu_func)


def unregister():
    bpy.utils.unregister_class(RenderSkybox)
    bpy.types.TOPBAR_MT_render.remove(menu_func)


if __name__ == "__main__":
    register()

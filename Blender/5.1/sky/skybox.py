import bpy, os, math
from mathutils import Vector, Matrix

# settings
face_size = 2048
file_format = 'PNG'

# output
out_dir = os.path.join(bpy.path.abspath("//"), "sky")
os.makedirs(out_dir, exist_ok=True)

# scene config
scene = bpy.context.scene
prev_resx = scene.render.resolution_x
prev_resy = scene.render.resolution_y
prev_ffmt = scene.render.image_settings.file_format
scene.render.resolution_x = face_size
scene.render.resolution_y = face_size
scene.render.image_settings.file_format = file_format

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

try:
    # render
    for name, dir, up in faces:
        right = up.cross(dir)

        cam_rot = Matrix((-right, up, -dir)).transposed()
        sky_cam.matrix_world = Matrix.Translation(sky_cam.location) @ cam_rot.to_4x4()

        scene.render.filepath = os.path.join(out_dir, f"{name}.png")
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

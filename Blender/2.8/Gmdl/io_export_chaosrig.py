bl_info = {
	"name":	"Export ChaosRig",
	"author": "ChaosTechnology",
	"blender": (2,80,0),
	"version": (0,0,1),
	"location":	"File > Import-Export",
	"description": "Exports to the .rig format",
	"category":	"Import-Export"
}

import bpy
import struct
import mathutils
from math import radians

from bpy_extras.io_utils import ExportHelper
from bpy.props import BoolProperty

import chaosio

class ChaosRig_Exporter(bpy.types.Operator, ExportHelper):
	bl_idname = "rig_export.fmt";
	bl_label = "ChaosRig Export";
	bl_options = {'PRESET'};

	filename_ext = '.rig'

	flipAxis = BoolProperty(
		name = 'flip',
		description = 'flip y and z coordinates',
		default = True
	)

	def execute(self, context):
		bpy.path.ensure_ext(bpy.data.filepath, ".rig");

		selection = list(context.selected_objects);

		if len(selection) <= 0:
			raise NameError("No selection");
			return;
		if len(selection) > 1:
			raise NameError("Too many objects selected");
			return;

		armature = selection[0];

		if not (armature.type == 'ARMATURE'):
			raise NameError("Selected object is not an armature");
			return;

		file = open(self.filepath, 'wb');
		file.write(struct.pack("I", 1818520935));
		self.writeInheritance(file, armature.data);
		self.writeArmatureRest(file, armature.data, self.flipAxis);
		file.close();
		return {'FINISHED'};

	def writeInheritance(self, destFile, armature):
		#write actual armature data
		fileWrite = destFile.write;
		numBones = struct.pack("H", len(armature.bones));
		fileWrite(numBones);
		for b in armature.bones:
			fileWrite(struct.pack("H", len(b.name)));
			fileWrite(struct.pack("<%is" % len(b.name), bytes(b.name, "UTF8")));
			if b.parent is None:
				parent = struct.pack("H", 65535);
				fileWrite(parent);
			else:
				for j in range(0, len(armature.bones)):
					if b.parent == armature.bones[j]:
						parent = struct.pack("H", j);
						fileWrite(parent);
						break;

	def writeArmatureRest(self, destfile, armature, flip):
		for bone in armature.bones:
			boneRest = bone.matrix_local.copy();
			if flip:
				boneRest = mathutils.Matrix.Rotation(radians(-90.0), 4, 'X') @ mathutils.Matrix.Scale(-1.0, 4, (0.0, 1.0, 0.0)) @ boneRest;

			boneRest.invert();
			bRest3 = boneRest.to_3x3();
			boneRest.transpose();
			chaosio.writeMatrix(destfile, boneRest);
			destfile.write(struct.pack("f", bone.length));

	def invoke(self, context, event):
		context.window_manager.fileselect_add(self);
		return {'RUNNING_MODAL'};


def menu_func(self, context):
	self.layout.operator(ChaosRig_Exporter.bl_idname, text = "ChaosRig Export (.rig)");

def register():
    bpy.utils.register_class(ChaosRig_Exporter)
    bpy.types.TOPBAR_MT_file_export.append(menu_func)

def unregister():
    bpy.utils.unregister_class(ChaosRig_Exporter)
    bpy.types.TOPBAR_MT_file_export.remove(menu_func)

if __name__ == "__main__":
	register()

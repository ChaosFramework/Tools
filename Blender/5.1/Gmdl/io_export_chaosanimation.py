bl_info = {
	"name":	"Export ChaosAnimation",
	"author": "ChaosTechnology",
	"blender": (2,80,0),
	"version": (0,0,1),
	"location":	"File > Import-Export",
	"description": "Exports to the .anim format",
	"category":	"Import-Export"
}

import bpy
import struct
from math import nan
from bpy_extras.io_utils import ExportHelper
from bpy.props import BoolProperty

class ChaosAnim_Exporter(bpy.types.Operator, ExportHelper):
	bl_idname = "chaosanimation_export.fmt";
	bl_label = "ChaosAnimation Export";
	bl_options = {'PRESET'};

	filename_ext = '.anim'

	def execute(self, context):
		bpy.path.ensure_ext(bpy.data.filepath, ".anim");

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
		self.writeActions(file, armature);
		file.close();
		return {'FINISHED'};

	def writeActions(self, file, armature):
		print(str(len(bpy.data.actions)) + " actions:");
		file.write(struct.pack("I", bpy.context.scene.frame_end));
		file.write(struct.pack("H", len(bpy.data.actions)));
		for action in bpy.data.actions:
			file.write(struct.pack("H", len(action.name)));
			file.write(struct.pack("<%is" % len(action.name), bytes(action.name, "UTF8")));
			positionList = {};
			orientations = {};
			scale = {};
			boneList = [];
			for slot in action.slots:
				for layer in action.layers:
					for strip in layer.strips:
						if not hasattr(strip, "channelbag"):
							continue

						bag = strip.channelbag(slot)
						if bag and bag.fcurves:
							for fcu in bag.fcurves:
								if not fcu.data_path.startswith("pose.bones["):
									continue;
								boneName = fcu.data_path.split("\"")[1];
								keyType = fcu.data_path.split(".");
								keyType = keyType[len(keyType)-1];
								channel = fcu.array_index;
								print(fcu.data_path + " channel " + str(channel));
								if not boneName in boneList:
									boneList.append(boneName);

								if keyType == "location":
									if not (boneName in positionList):
										positionList[boneName] = {};
									for keyframe in fcu.keyframe_points:
										if (not keyframe.co.x in positionList[boneName]):
											positionList[boneName][keyframe.co.x] = [nan, nan, nan];
										positionList[boneName][keyframe.co.x][channel] = keyframe.co.y;

								if keyType == "rotation_quaternion":
									if not (boneName in orientations):
										orientations[boneName] = {};
									for keyframe in fcu.keyframe_points:
										if (not keyframe.co.x in orientations[boneName]):
											orientations[boneName][keyframe.co.x] = [nan, nan, nan, nan];
										orientations[boneName][keyframe.co.x][channel] = keyframe.co.y;

								if keyType == "scale":
									if not (boneName in scale):
										scale[boneName] = {};
									for keyframe in fcu.keyframe_points:
										if (not keyframe.co.x in scale[boneName]):
											scale[boneName][keyframe.co.x] = [nan, nan, nan];
										scale[boneName][keyframe.co.x][channel] = keyframe.co.y;

							file.write(struct.pack("H", len(boneList)));
							for bone in boneList:
								file.write(struct.pack("H", len(bone)));
								file.write(struct.pack("<%is" % len(bone), bytes(bone, "UTF8")));

								if (bone in scale):
									file.write(struct.pack("H", len(scale[bone])));
									for key, sca in scale[bone].items():
										file.write(struct.pack("f", key))
										file.write(struct.pack("f", sca[0]));
										file.write(struct.pack("f", sca[1]));
										file.write(struct.pack("f", sca[2]));
								else:
									file.write(struct.pack("H", 0));

								if (bone in orientations):
									file.write(struct.pack("H", len(orientations[bone])));
									for key, ori in orientations[bone].items():
										file.write(struct.pack("f", key));
										file.write(struct.pack("f", ori[0]));
										file.write(struct.pack("f", ori[1]));
										file.write(struct.pack("f", ori[2]));
										file.write(struct.pack("f", ori[3]));
								else:
									file.write(struct.pack("H", 0));

								if (bone in positionList):
									file.write(struct.pack("H", len(positionList[bone])));
									for key, pos in positionList[bone].items():
										file.write(struct.pack("f", key))
										file.write(struct.pack("f", pos[0]));
										file.write(struct.pack("f", pos[1]));
										file.write(struct.pack("f", pos[2]));
								else:
									file.write(struct.pack("H", 0));

	def invoke(self, context, event):
		context.window_manager.fileselect_add(self);
		return {'RUNNING_MODAL'};

def menu_func(self, context):
	self.layout.operator(ChaosAnim_Exporter.bl_idname, text = "ChaosAnimation Export (.anim)");

def register():
    bpy.utils.register_class(ChaosAnim_Exporter)
    bpy.types.TOPBAR_MT_file_export.append(menu_func)

def unregister():
    bpy.utils.unregister_class(ChaosAnim_Exporter)
    bpy.types.TOPBAR_MT_file_export.remove(menu_func)

if __name__ == "__main__":
	register()

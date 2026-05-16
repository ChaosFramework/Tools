bl_info = {
    "name": "Export ChaosMesh",
    "author": "ChaosTechnology",
    "blender": (5, 1, 0),
    "version": (0,0,1),
    "location": "File > Import-Export",
    "description": "Exports to the .gmdl format",
    "category": "Import-Export"
}

import bpy
import struct
import bmesh
from math import inf

from bpy_extras.io_utils import ExportHelper
from bpy.props import BoolProperty, StringProperty

import chaosio
import chaosutil

class ChaosMesh_Exporter(bpy.types.Operator, ExportHelper):
    bl_idname = "gmdl_export.fmt";
    bl_label = "ChaosMesh Export";
    bl_options = {'PRESET'};

    filename_ext = '.gmdl'
    filter_glob: StringProperty(default="*.gmdl", options={'HIDDEN'})

    animated: BoolProperty(
        name = 'animated',
        description = '-',
        default = False
    )

    flipAxis: BoolProperty(
        name = 'flip',
        description = 'flip y and z coordinates',
        default = True
    )

    selected: BoolProperty(
        name = 'selected',
        description = 'only export selected',
        default = True
    )

    includeCurves: BoolProperty(
        name="includeCurves",
        description="convert curves to meshes and export them",
        default=True
    )

    applyTransforms: BoolProperty(
        name = 'applyTransforms',
        description = 'apply object transforms',
        default = True
    )

    applyModifiers: BoolProperty(
        name = 'applyModifiers',
        description = 'applies all modifiers before exporting',
        default = True
    )

    triangulate: BoolProperty(
        name = 'triangulate',
        description = 'triangulate faces',
        default = True
    )

    def execute(self, context):
        bpy.path.ensure_ext(bpy.data.filepath, ".gmdl");

        oldSelection = context.selected_objects;
        oldActive = context.view_layer.objects.active;

        if self.selected:
            relevant = list(context.selected_objects);
        else:
            relevant = list(context.scene.objects);

        # Collect the objects that are actually meshes
        meshObjs = [];
        for obj in relevant:
            if obj.type == 'MESH' or (self.includeCurves and obj.type=='CURVE'):
                meshObjs.append(obj);

        if len(meshObjs) <= 0:
            raise NameError('Selection does not contain any meshes');
            return;

        # restore selection and active object
        # - if applyTransforms is not set, the active object's location will be the origin of the joined geometry
        # - if no active object is present or the active object was not a mesh: choose first valid object as active
        targetActive = None;
        if oldActive in meshObjs:
            targetActive = oldActive;
        else:
            targetActive = meshObjs[0];
        chaosutil.setSelection(context, meshObjs, targetActive);

        bpy.ops.object.duplicate();
        meshObjs = context.selected_objects;
        targetActive = context.view_layer.objects.active;

        if self.includeCurves:
            for curve in meshObjs:
                if curve.type == 'CURVE':
                    chaosutil.setSelection(context, [curve], curve);
                    bpy.ops.object.convert(target='MESH');
            chaosutil.setSelection(context, meshObjs, targetActive);

        if self.applyModifiers:
            for meshObj in meshObjs:
                chaosutil.setSelection(context, [meshObj], meshObj);
                for mod in meshObj.modifiers:
                    bpy.ops.object.modifier_apply(modifier=mod.name);
            chaosutil.setSelection(context, meshObjs, targetActive);

        bpy.ops.object.join();

        if self.applyTransforms:
            bpy.ops.object.transform_apply(location = True, scale = True, rotation = True)

        meshObj = context.view_layer.objects.active;

        if meshObj.data is None:
            raise NameError('Mesh does not have data');
            return {'FINISHED'};

        file = open(self.filepath, 'wb');
        file.write(struct.pack("I", 1818520935));
        info = 0;
        if self.animated:
            info = info + 1;
        file.write(struct.pack("B", info));
        self.writeModel(file, meshObj);
        file.close();

        bpy.data.meshes.remove(meshObj.data);
        bpy.ops.object.delete();
        chaosutil.setSelection(context, oldSelection, oldActive);
        return {'FINISHED'};


    def writeModel(self, destFile, mesh):
        fileWrite = destFile.write;

        if self.triangulate:
            bm = bmesh.new();
            bm.from_mesh(mesh.data);
            bmesh.ops.triangulate(bm, faces=bm.faces[:]);
            bm.to_mesh(mesh.data);
            bm.free();

        #get actual mesh data
        vertices = [];
        vertexAppend = vertices.append;
        vertexOpt = {};
        faces = [];
        numTexCoord = len(mesh.data.uv_layers);
        vertexSize = 2 + numTexCoord;

        currentIndex = 0;

        for face in mesh.data.polygons:
            indexFace = [];
            indexFaceAppend = indexFace.append;
            if (not self.flipAxis):
                indexFaceAppend(len(face.vertices));
            i = 0;

            for index in list(face.vertices):
                attributes = [];
                attributeAppend = attributes.append;
                attributeAppend(currentIndex);
                coord = list(mesh.data.vertices[index].co);
                if self.flipAxis:
                    coord[1], coord[2] = coord[2], coord[1];
                attributeAppend(coord);

                if face.use_smooth:
                    norm = list(mesh.data.vertices[index].normal);
                else:
                    norm = list(face.normal);
                if self.flipAxis:
                    norm[1], norm[2] = norm[2], norm[1];
                attributeAppend(norm);

                for uv_layer in mesh.data.uv_layers:
                    uv_coord = list(uv_layer.data[face.loop_indices[i]].uv);
                    uv_coord[1] = 1 - uv_coord[1];
                    attributeAppend(uv_coord);

                if self.animated:
                    bones = [];
                    weights = [];
                    length = len(mesh.data.vertices[index].groups.values());
                    for k in range(0, length):
                        bone = mesh.data.vertices[index].groups[k];
                        bones.append(bone.group);
                        weights.append(bone.weight);
                    while len(weights) > 4:
                        minWeight = inf;
                        remove = -1;
                        for j in range(0, len(weights)):
                            if weights[j] < minWeight:
                                remove = j;
                                minWeight = weights[j];
                        del weights[remove];
                        del bones[remove];
                    for j in range(length, 4):
                        bones.append(0);
                        weights.append(0);
                    attributeAppend(bones);
                    attributeAppend(weights);

                i += 1;
                equalIndex = -1;
                testVertices = vertexOpt.get(coord[0], []);

                for testVertex in testVertices:
                    differs = False;
                    for attributeIndex in range(1, len(testVertex)):
                        for innerIndex in range(0, len(testVertex[attributeIndex])):
                            if (testVertex[attributeIndex][innerIndex] != attributes[attributeIndex][innerIndex]): differs = True; break;
                    if (not differs): equalIndex = testVertex[0];

                if (equalIndex == -1):
                    vertexAppend(attributes);
                    testVertices.append(attributes);
                    indexFaceAppend(currentIndex);
                    currentIndex += 1;
                    vertexOpt.update({coord[0]: testVertices});
                else:
                    indexFaceAppend(equalIndex);

            #if the culling is inverted, add the number of vertices for this face last since it will be flipped to the front of the list
            if (self.flipAxis):
                indexFaceAppend(len(face.vertices));
            faces.append(indexFace);

        #write mesh data

        #numTexCoords
        fileWrite(struct.pack("B", numTexCoord));

        #number of faces
        fileWrite(struct.pack("i", len(faces)));

        #number of vertices
        fileWrite(struct.pack("i", len(vertices)));

        #write vertices
        for vert in vertices:
            vert.pop(0);
            for i in range(0, vertexSize):
                chaosio.writeListFloat(destFile, vert[i]);

        #write indices
        if (self.flipAxis):
            for f in faces:
                chaosio.writeListIntFlipped(destFile, f);
        else:
            for f in faces:
                chaosio.writeListInt(destFile, f);

        if self.animated:
            for vert in vertices:
                chaosio.writeListFloat(destFile, vert[vertexSize]);
                chaosio.writeListFloat(destFile, vert[vertexSize + 1]);

            destFile.write(struct.pack("H", len(mesh.vertex_groups)));
            for currentGroup in mesh.vertex_groups:
                destFile.write(struct.pack("H", len(currentGroup.name)));
                destFile.write(struct.pack("<%is" % len(currentGroup.name), bytes(currentGroup.name, "UTF8")));


    def invoke(self, context, event):
        context.window_manager.fileselect_add(self);
        return {'RUNNING_MODAL'};


    def draw(self, context):
        layout = self.layout
        layout.prop(self, "animated")
        layout.prop(self, "flipAxis")
        layout.prop(self, "selected")
        layout.prop(self, "includeCurves")
        layout.prop(self, "applyTransforms")
        layout.prop(self, "applyModifiers")
        layout.prop(self, "triangulate")


def menu_func(self, context):
    self.layout.operator(ChaosMesh_Exporter.bl_idname, text = "ChaosMesh Export (.gmdl)");


def register():
    bpy.utils.register_class(ChaosMesh_Exporter)
    bpy.types.TOPBAR_MT_file_export.append(menu_func)


def unregister():
    bpy.utils.unregister_class(ChaosMesh_Exporter)
    bpy.types.TOPBAR_MT_file_export.remove(menu_func)


if __name__ == "__main__":
    register()

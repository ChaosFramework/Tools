import struct

def writeListFloat(destFile, lst):
	for i in range(0, len(lst)):
		data = struct.pack("f", lst[i]);
		destFile.write(data);

def writeMatrix(destFile, mat):
	writeListFloat(destFile, list(mat[0]));
	writeListFloat(destFile, list(mat[1]));
	writeListFloat(destFile, list(mat[2]));
	writeListFloat(destFile, list(mat[3]));

def writeListInt(destFile, lst):
	for i in lst:
		data = struct.pack("I", i);
		destFile.write(data);

def writeListIntFlipped(destFile, lst):
	for i in reversed(lst):
		data = struct.pack("I", i);
		destFile.write(data);

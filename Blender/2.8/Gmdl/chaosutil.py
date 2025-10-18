def setSelection(context, selected, active):
	context.view_layer.objects.active = None;
	for obj in context.selected_objects:
		obj.select_set(False)

	for obj in selected:
		obj.select_set(True)
	context.view_layer.objects.active = active;

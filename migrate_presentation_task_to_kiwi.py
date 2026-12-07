#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# Copyright (C) migrate_presentation_task_to_kiwi.py 2026 AKKODIS INGENIERIE PRODUIT SAS (support@3djuump.com)
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

import json
import struct
from pathlib import Path
from datetime import datetime
import traceback
import uuid
import base64
import math
import re
import sys
import traceback

layerValue = 0
filter_colors = {}

def gen_uuid():
	return str(uuid.uuid4())

def migrate(dataToMigrate, targetPrj, dictThumbNails, resizeMode):
	
	presentation_revinfo = dataToMigrate.get("revinfo", [])
	
	lSlide = []
	if dataToMigrate:
		data_contents = dataToMigrate.get("contents", {})
	for item in data_contents:
		if item.get("type") == "slide":
			lSlide.append(item)

	new_slide_data = []

	for slide in lSlide:
		
		#Camera
		cameraID = slide["data"]["camera"]
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == cameraID:
				cameraInfo = data
		#CutPlanes
		cutPlanesID = slide["data"]["cutplanes"]	
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == cutPlanesID:
				cutPlanesInfo = data
		#Legend
		legendID = slide["data"]["legend"]
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == legendID:
				legendInfo = data
		#Annotation
		annotationID = slide["data"]["annotation"]
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == annotationID:
				annotationInfo = data
		#conf
		confID = slide["data"]["applicableconf"]
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == confID:
				confInfo = data
		#Visibility
		visibilityID = slide["data"]["visibility"]
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == visibilityID:
				visibilityInfo = data
	
		#Colorisation
		colorisationID = slide["data"]["colors"]
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == colorisationID:
				colorisationInfo = data

		build_id = presentation_revinfo.get("buildid", "")

		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == cameraID:
				thumbnailData = data.get("data")
				aceThumbnailID = thumbnailData.get("thumbnailId")
		
		if aceThumbnailID != "":
			for i, key in enumerate(dictThumbNails):
				if key == aceThumbnailID:
					thumbnail_ID = i
					break
		else:
			thumbnail_ID = 0

		
		frustum = cameraInfo["data"]["frustum"]
		ySize = -(frustum[2] -frustum[3])
		xSize = -(frustum[4] - frustum[5])
		aspectRatio = xSize/ySize

		lKiwiSlideSize = None
		# Compute a kiwi slide size that fits the original aspect ratio, we want to have the biggest side length equal to 1920
		if aspectRatio > 1.:
			# Landscape
			lKiwiSlideSize = (1920,1920/aspectRatio)
		else:
			# Portrait
			lKiwiSlideSize = (1920*aspectRatio,1920)


		slideHeight = lKiwiSlideSize[1]
		slideWidth = lKiwiSlideSize[0]

		lContext = build_context(cameraInfo,data_contents,slide["revinfo"]["id"], build_id, cutPlanesInfo, legendInfo, annotationInfo, confInfo, visibilityInfo, colorisationInfo)
		# Build slide data (can add more fields as needed)
		context_str = json.dumps(lContext)
		stage_data = [
			{
				"id": slide["revinfo"]["id"],
				"shape": {
					"type": "image",
					"config": {
						"width": slideWidth,
						"height": slideHeight,
						"src": thumbnail_ID,
						"x": 0,
						"y": 0,
						"context": context_str,
						# originalSize must be in pixels (Kiwi uses it as the re-render
						# thumbnailSize during migration), not in frustum world units
						"originalSize": [slideWidth, slideHeight],
					}
				}
			}
		]

		# Get the comment from the html
		commentHtml = slide["data"]["description"]
		commenttxt = findCommentText(commentHtml)
		output = "\n".join(commenttxt)
		ammountOfLines = len(commenttxt)

		if len(commenttxt) != 0:
			stage_data.append({
				"id": gen_uuid(),
				"shape": {
					"type": "text",
					"config": {
						"x": 24,
						"y": slideHeight - (50 * ammountOfLines),
						"cornerRadius": 4,
						"fill": "white",
						"stroke": None,
						"strokeWidth": 4.5,
						"align": "center",
						"verticalAlign": "middle",
						"fontSize": 22,
						"fontColor": "black",
						"fontStyle": "normal",
						"borderMode": "outer",
						"width": slideWidth,
						"height": 60 * ammountOfLines,
						"scaleX": 1,
						"scaleY": 1,
						"text": output
					}
				}
			})
		#-------------------------------------------LEGEND ----------------------------------------------
		legendValue = legendInfo["data"]["parameters"]
		margin = 10
		if legendValue != {}:
			if legendValue.get("title"):
				fontSize = 22

		legendx = margin
		legendy = margin
		yLegendForColor = margin

		if legendValue != {}:
			if legendValue.get("title"):
				stage_data.append({
					"id": gen_uuid(),
					"shape": {
						"type": "text",
						"config": {
							"x": legendx,
							"y": legendy,
							"cornerRadius": 4,
							"fill": None,
							"stroke": None,
							"strokeWidth": 4.5,
							"align": "left",
							"verticalAlign": "middle",
							"fontSize": fontSize,
							"fontColor": "black",
							"fontStyle": "normal",
							"borderMode": "outer",
							"width": fontSize * len(slide["data"]["name"]) * 2,
							"height": 50,
							"scaleX": 1,
							"scaleY": 1,
							"text": slide["data"]["name"]
						}
					}
				})
				yLegendForColor += 50
			for name in filter_colors:
	
				if legendValue.get("color"):
					stage_data.append({
						"id": gen_uuid(),
						"shape": {
							"type": "text",
							"config": {
								"x": legendx + 50,
								"y": yLegendForColor,
								"cornerRadius": 4,
								"fill": None,
								"stroke": None,
								"strokeWidth": 4.5,
								"align": "left",
								"verticalAlign": "bottom",
								"fontSize": fontSize,
								"fontColor": "black",
								"fontStyle": "normal",
								"borderMode": "outer",
								"width": fontSize * len(name) * 2,
								"height": 50,
								"scaleX": 1,
								"scaleY": 1,
								"text": name
							}
						}
					})
					yLegendForColor -= 10
					currColor = filter_colors[name]
					hex_color = currColor.lstrip("#")

					if len(hex_color) == 3:
						hex_color = "".join([c*2 for c in hex_color])

					r = str(int(hex_color[0:2], 16))
					g = str(int(hex_color[2:4], 16))
					b = str(int(hex_color[4:6], 16))
					fill = "rgba(" + r + "," + g + "," + b + " ,1)"
					#Draw small square with fill value as color
					stage_data.append({
						"id": gen_uuid(),
						"shape": {
							"config": {
								"x": legendx,
								"y": yLegendForColor,
								"cornerRadius": 0,
								"fill": fill,
								"stroke": "rgba(0,0,0 ,0)",
								"strokeWidth": 4.5,
								"dash": [],
								"width": 40,
								"height": 40
							},
							"type": "rect"
						}
					})
					yLegendForColor += 60

		new_slide_data.append({
			"id": slide["revinfo"]["id"],
			"name": slide["data"]["name"],
			"thumbnail": thumbnail_ID,
			"stageData": stage_data,
			"cartridgeDict": {},
			"frame": {
				"width": slideWidth,
				"height": slideHeight,
				"x": 225,
				"y": 20,
				"offset": {"x": 0, "y": 0},
				"zoom": 1
			}
		})
		# ------------------------------------------------ Start Add other objects --------------------------------------------------------
		text_margin = 24
		for data in data_contents:
			primitivesID = cameraInfo["data"]["drawing"]
			itemRevInfo = data.get("type")

			if itemRevInfo == "drawing" and data["revinfo"]["id"] == primitivesID:
				items = data["data"]["primitives"]

				for drawing in items:
					itemType = drawing.get("type")
					if itemType == "Line":
						points = drawing["line"]
						init= [points[0], points[1]]
						final= [points[2], points[3]]
						initlKiwiPointLine = convertPointFromNative2Kiwi(init, slideWidth, slideHeight, resizeMode)
						finalKiwiPointLine = convertPointFromNative2Kiwi(final, slideWidth, slideHeight, resizeMode)

						arrowendType = drawing["parameters"]["arrowHeadEnd"]
						pointerEndType = "regular"
						if arrowendType == 0:
							pointerEndType = "None"		
						if arrowendType == 1:
							pointerEndType = "regular"
						if arrowendType == 3:
							pointerEndType = "circle"
						if arrowendType == 4:
							pointerEndType = "square"
						if arrowendType == 5:
							pointerEndType = "losange"
						strokeWidth = drawing["parameters"]["borderSize"]
						stage_data.append({
							"id": "line_" + gen_uuid(),
							"shape": {
								"config": {
									"x": 0,
									"y": 0,
									"points": [
										initlKiwiPointLine[0],
										initlKiwiPointLine[1],
										finalKiwiPointLine[0],
										finalKiwiPointLine[1]
									],
									"fill": "black",
									"stroke": "black",
									"strokeWidth": strokeWidth,
									"dash": [],
									"lineJoin": "round",
									"draggable": True,
									"pointerAtBeginning": False,
									"pointerAtEnding": False,
									"pointerEndType": pointerEndType,
									"pointerStartType": "none"
								},
								"type": "line"
							}
						})
					if itemType == "FreeForm":
						continue
					if itemType == "Text":
						texthtml = drawing["html"]
						fontSize = drawing["parameters"]["fontSize"]/1.3
						width = convertSizeFromNative2Kiwi((drawing["width"],1.), slideWidth, slideHeight, resizeMode)
						lKiwiPoint = convertPointFromNative2Kiwi(drawing["pos"], slideWidth, slideHeight, resizeMode)
						stage_data.append({
						"id": gen_uuid(),
						"shape": {
							"type": "text",
							"config": {
								"x": lKiwiPoint[0] + text_margin,
								"y": lKiwiPoint[1] + text_margin,
								"cornerRadius": 4,
								"fill": None,
								"stroke": "black",
								"strokeWidth": drawing["parameters"]["borderSize"],
								"align": "left",
								"verticalAlign": "top",
								"fontSize": fontSize,
								"fontColor": "black",
								"fontStyle": "normal",
								"borderMode": "outer",
								"width": width[0],
								"height": drawing["parameters"]["fontSize"]*2,
								"scaleX": 1,
								"scaleY": 1,
								"text": texthtml
							}
						}
					})
					if itemType == "Callout":
						points = drawing["line"]
						init = [points[0], points[1]]
						final = [points[2], points[3]]
						initlKiwiPointLine = convertPointFromNative2Kiwi(init, slideWidth, slideHeight, resizeMode)
						finalKiwiPointLine = convertPointFromNative2Kiwi(final, slideWidth, slideHeight, resizeMode)
						texthtml = drawing["html"]
						width = drawing["width"]
						arrowendType = drawing["parameters"]["arrowHeadStart"]
						pointerEndType = "regular"
						if arrowendType == 0:
							pointerEndType = "None"		
						if arrowendType == 1:
							pointerEndType = "regular"
						if arrowendType == 3:
							pointerEndType = "circle"
						if arrowendType == 4:
							pointerEndType = "square"
						if arrowendType == 5:
							pointerEndType = "losange"
						fontSize = drawing["parameters"]["fontSize"]/1.3
						lKiwiPoint = convertPointFromNative2Kiwi( drawing["pos"], slideWidth, slideHeight, resizeMode)
						stage_data.append({
						"id": gen_uuid(),
						"shape": {
							"config": {
								"x": lKiwiPoint[0],
								"y": lKiwiPoint[1],
								"source": gen_uuid(),
								"fontSize": fontSize,
								"fontColor": "black",
								"fontStyle": "normal",
								"fill": "rgba(74,74,74 ,0)",
								"stroke": "rgba(74,74,74 ,1)",
								"strokeWidth": "2.25",
								"cornerRadius": 4,
								"borderMode": "outer",
								"presetId": gen_uuid(),
								"anchor": "auto",
								"align": "center",
								"verticalAlign": "middle",
								"arrowprops": {
									"background": False,
									"fill": "none",
									"pointerAtBeginning": False,
									"pointerAtEnding": False,
									"pointerEndType": pointerEndType,
									"pointerStartType": "none",
									"stroke": "rgba(74,74,74 ,1)",
									"strokeWidth": 2.25,
									"points": [
										lKiwiPoint[0],
										lKiwiPoint[1],
										initlKiwiPointLine[0],
										initlKiwiPointLine[1]
									]
								},
								"calloutType": 1,
								"height": 70,
								"text": texthtml,
								"width": len(texthtml)*fontSize*3
							},
							"type": "callout"
						}
					})
					if itemType == "Image":
						b64 = dictThumbNails[drawing["resourceid"]]
						pngdata = base64.b64decode(b64)
						width, height = struct.unpack(">II", pngdata[16:24])
						scale = drawing["scale"]
						width = width * scale
						height = height * scale
						originalpos = drawing["center"] + [width, height]
						lKiwiPoint, lKiwiSize = convertRectFromNative2Kiwi( originalpos, slideWidth, slideHeight, resizeMode)
						key = drawing["resourceid"]
						elliX = lKiwiPoint[0] - (lKiwiSize[0]/2)
						elliY = lKiwiPoint[1] - (lKiwiSize[1]/2)
						index = list(dictThumbNails.keys()).index(key)
						stage_data.append({
							"id": gen_uuid(),
							"shape": {
								"type": "image",
								"config": {
									"src": index,
									"stroke": "transparent",
									"cornerRadius": 0,
									"height": lKiwiSize[1],
									"width": lKiwiSize[0],
									"x": elliX,
									"y": elliY
								}
							}
						})
					if itemType == "Ellipse":
						currColor = drawing["parameters"]["fillColor"]
						hex_color = currColor.lstrip("#")

						if len(hex_color) == 3:
							hex_color = "".join([c*2 for c in hex_color])

						r = str(int(hex_color[2:4], 16))
						g = str(int(hex_color[4:6], 16))
						b = str(int(hex_color[6:8], 16))
						a = str(int(hex_color[0:2], 16) / 255)
						#Assuming a = 1
						fill = "rgba(" + r + "," + g + "," + b + " ," + a + ")"
						originalpos = drawing["rect"]
						lKiwiPoint, lKiwiSize = convertRectFromNative2Kiwi( originalpos, slideWidth, slideHeight, resizeMode)
						elliX = lKiwiPoint[0] + (lKiwiSize[0]/2)
						elliY = lKiwiPoint[1] + (lKiwiSize[1]/2)
						stage_data.append({
							"id": gen_uuid(),
							"shape": {
								"config": {
									"x": elliX,
									"y": elliY,
									"fill": fill,
									"stroke": "black",
									"strokeWidth": 4.5,
									"dash": [],
									"width": lKiwiSize[0],
									"height": lKiwiSize[1]
								},
								"type": "ellipse"
							}
						})
					if itemType == "Rectangle":
						
						currColor = drawing["parameters"]["fillColor"]
						hex_color = currColor.lstrip("#")

						if len(hex_color) == 3:
							hex_color = "".join([c*2 for c in hex_color])

						r = str(int(hex_color[2:4], 16))
						g = str(int(hex_color[4:6], 16))
						b = str(int(hex_color[6:8], 16))
						a = str(int(hex_color[0:2], 16) / 255)
						fill = "rgba(" + r + "," + g + "," + b + " ," + a + ")"

						lKiwiPoint, lKiwiSize = convertRectFromNative2Kiwi( drawing["rect"], slideWidth, slideHeight, resizeMode)
						lKiwiPoint = (lKiwiPoint[0],lKiwiPoint[1])
						stage_data.append({
						"id": gen_uuid(),
						"shape": {
							"config": {
								"x": lKiwiPoint[0],
								"y": lKiwiPoint[1],
								"cornerRadius": 0,
								"fill": fill,
								"stroke": "black",
								"strokeWidth":drawing["parameters"]["borderSize"],
								"dash": [],
								"width": lKiwiSize[0],
								"height": lKiwiSize[1]
							},
							"type": "rect"
						}
					})
	
	# ------------------------------------------------ End Add other objects --------------------------------------------------------
	# convert ISO date string to timestamp in milliseconds
	builddate_iso = presentation_revinfo.get("builddate", "1970-01-01T00:00:00+00:00")
	try:
		dt = datetime.fromisoformat(builddate_iso.replace("Z", "+00:00"))
		builddate_ts = int(dt.timestamp() * 1000)
	except Exception:
		builddate_ts = 0 # fallback if date is missing

	#BuildassetHeader
	assetHeader = {
		"appname": [
			"com.3djuump.kiwi",
			"com.3djuump.kiwiplayer"
		],
		"apptype": "KiwiPresentation",
		"description": dataToMigrate.get("desc", ""),
		"id": dataToMigrate.get("id", "ff71bc6c417e46bd9e97d60cd5ecf7fb"),
		"name": dataToMigrate.get("name", ""),
		"path": "",
		"rev": dataToMigrate.get("rev", ""),
		"revinfo": [
			{
				"applicationid": "com.3djuump.kiwi",
				"buildcomment": presentation_revinfo.get("comment", ""),
				"buildid": build_id,
				"comment": presentation_revinfo.get("comment", "Migration"),
				"commitTypes": ["creation"],
				"date": builddate_ts,
				"openingbuildtags":[],
				"projectcomment": "",
				"projectid": targetPrj,
				"securitytags": "",
				"user": presentation_revinfo.get("saveuser", ""),
				"username": presentation_revinfo.get("saveusername", "")
			}
		],
		"securitydescriptor": {
			"frozen": False,
			"prj": targetPrj,
			"r": [],
			"rw": []
		},
		"tags": dataToMigrate.get("tags", []),
		"ver": "4.0"
	}
 
	# --- Build final migrated json ---
	new = {
		"version": 2,
		"slideData": new_slide_data,
		"cartridgeDict": {},
		"cartridges": [],
	}

	return new, assetHeader

def convertPointFromNative2Kiwi(point,slideWidth, slideHeight, resizeMode):
	# Native client 2D primitive space is a square of 1920x1920 with origin in screen center (bottom left -960;-960)
	lNativeClientSceneSize = None
	if resizeMode:
		lNativeClientSceneSize = (1920*(slideWidth/slideHeight),1920)
	else:
		lNativeClientSceneSize = (1920,1920/(slideWidth/slideHeight))

	lKiwiScaleFactor = slideWidth/lNativeClientSceneSize[0]

	return (point[0]*lKiwiScaleFactor + slideWidth/2, point[1]*lKiwiScaleFactor + slideHeight/2 )

def convertSizeFromNative2Kiwi(size,slideWidth, slideHeight, resizeMode):
	lNativeClientSceneSize = None
	if resizeMode:
		lNativeClientSceneSize = (1920*(slideWidth/slideHeight),1920)
	else:
		lNativeClientSceneSize = (1920,1920/(slideWidth/slideHeight))

	lKiwiScaleFactor = slideWidth/lNativeClientSceneSize[0]
	return (size[0]*lKiwiScaleFactor,size[1]*lKiwiScaleFactor)
	
 
def convertRectFromNative2Kiwi(rect, slideWidth, slideHeight, resizeMode):
	# Native client coordinate x, y, w, h with w/h that might be negative :D
	lPointNativeA = (rect[0], rect[1])
	lPointNativeB = (lPointNativeA[0] + rect[2], lPointNativeA[1] + rect[3])
	# recompute top left origin for kiwi with a real (positive) size
	lOriginTmp = (min(lPointNativeA[0],lPointNativeB[0]),min(lPointNativeA[1],lPointNativeB[1]))
	lSizeTmp = (abs(lPointNativeA[0]-lPointNativeB[0]),abs(lPointNativeA[1]-lPointNativeB[1]))
	
	lRectOrigin = convertPointFromNative2Kiwi(lOriginTmp,slideWidth,slideHeight,resizeMode)
	lRectSize = convertSizeFromNative2Kiwi(lSizeTmp,slideWidth,slideHeight,resizeMode)
	return (lRectOrigin,lRectSize)

def findCommentText(html):
	# Extract content inside <p> tags
	matches = re.findall(r'<p[^>]*>(.*?)</p>', html, flags=re.DOTALL)
	
	# Replace <br> or <br /> with newline
	cleaned = [re.sub(r'<br\s*/?>', '\n', m, flags=re.IGNORECASE) for m in matches]
	
	return cleaned
 
def quat_to_matrix(q):
	rkRot = [0]*9
	fTx = (2.0)*q[1]
	fTy = (2.0)*q[2]
	fTz = (2.0)*q[3]

	fTwx = fTx*q[0]
	fTwy = fTy*q[0]
	fTwz = fTz*q[0]
	fTxx = fTx*q[1]
	fTxy = fTy*q[1]
	fTxz = fTz*q[1]
	fTyy = fTy*q[2]
	fTyz = fTz*q[2]
	fTzz = fTz*q[3]

	rkRot[0] = 1.0-(fTyy+fTzz)
	rkRot[1] = fTxy-fTwz
	rkRot[2] = fTxz+fTwy
	rkRot[3] = fTxy+fTwz
	rkRot[4] = 1.0-(fTxx+fTzz)
	rkRot[5] = fTyz-fTwx
	rkRot[6] = fTxz-fTwy
	rkRot[7] = fTyz+fTwx
	rkRot[8] = 1.0-(fTxx+fTyy)
 
	return rkRot


def compute_fov(frustum, horizontal=False):
	near = frustum[0]

	if horizontal:
		right = frustum[5]
		fov = 2 * math.atan(right / near)
	else:
		top = frustum[3]
		fov = 2 * math.atan(top / near)

	return math.degrees(fov)

def convert_camera(old_camera):
	data = old_camera["data"]
	p = data["parameters"]
	frustum = data["frustum"]

	location = p[0:3]
	quaternion = p[3:7]
	coi = p[7:10]

	R = quat_to_matrix(quaternion)

	dvector = R[3:6] # forward
	uvector = R[6:9] # up
	rvector = R[0:3] # right

	horizontal = False
	fov = round(compute_fov(frustum, horizontal))

	camera = {
		"location": location,
		"dvector": dvector,
		"uvector": uvector,
		"rvector": rvector,
		"coi": coi,
		"frontdir": [1, 0, 0],
		"topdir": [0, 0, 1],
		"projection": {
			"isperspective": True,
			"projectionvalue": fov,
			"horizontal": horizontal
		}
	}
	return camera
	
def build_context(old_camera,data_contents, slide_id, build_id, cutPlanesInfo, legendInfo, annotationInfo, confInfo, VisibilityInfo, colorisationInfo):
	camera = convert_camera(old_camera)

	allPartWsId = "all_part_ws_" + gen_uuid()
	colorationWsId = "coloration_ws_" + gen_uuid()
	configWsId = "configuration_ws_" + gen_uuid()
	layersrWsId = "layers_ws_" + gen_uuid()
	quickHiddenWsId = "quick_hidden_ws_" + gen_uuid()
	globalWsId = "global_ws_" + gen_uuid()
	visibilityWsId = "visibility_ws_" + gen_uuid()
	
	#-------------------------Prepare context -------------------------
	context = {
		"app": {
			"allPartWsId": allPartWsId,
			"buildId": build_id,
			"colorationWsId": colorationWsId,
			"confWsId": configWsId,
			"cutplanes": [],
			"filterWsId": layersrWsId,
			"quickHiddenWsId": quickHiddenWsId,
			"layers": [],
			"measures": [],
			"quickColors": [],
			"securityTags": [],
			"visibilityWsId": visibilityWsId,
			"views": [],
			"appAnnotations": []
		},
		"dataSession": {
			"type": "datasessioncontext",
			"version" : 2,
			"workingsets": 
			[
				{
					"id": globalWsId,
					"type": "workingset",
					"filters": [],
					"dependencies": [],
					"enabled": True,
					"retrieval": "geometric_and_part_instance_ids",
					"configurationids": [],
					"behavior": 7
				},
				{
					"id": colorationWsId,
					"type": "workingset",
					"filters": [],
					"dependencies": [],
					"enabled": True,
					"retrieval": "none",
					"configurationids": [],
					"behavior": 3
				},
				{
					"id": quickHiddenWsId,
					"type": "workingset",
					"filters": [],
					"dependencies": [],
					"enabled": True,
					"retrieval": "geometric_and_part_instance_ids",
					"configurationids": [],
					"behavior": 5
				},
				{
					"id": allPartWsId,
					"type": "workingset",
					"filters": [],
					"dependencies": [],
					"enabled": True,
					"retrieval": "geometric_and_part_instance_ids",
					"configurationids": [],
					"behavior": 0
				},
				{
					"id": visibilityWsId,
					"type": "workingset",
					"filters": [],
					"dependencies": [
						{
							"op": "and",
							"id": layersrWsId
						},
						{
							"op": "and",
							"id": configWsId
						}
					 ],
					"enabled": True,
					"retrieval": "geometric_and_part_instance_ids",
					"configurationids": [],
					"behavior": 3
				},
				{
					"id": configWsId,
					"type": "workingset",
					"filters": [],
					"dependencies": [],
					"enabled": True,
					"retrieval": "geometric_and_part_instance_ids",
					"configurationids": [],
					"behavior": 7
				},
				{
				"id": layersrWsId,
				"type": "workingset",
				"filters": [],
				"dependencies": [
					{
						"op": "or",
						"id": allPartWsId
					}
				],
				"enabled": True,
				"retrieval": "none",
				"configurationids": [],
				"behavior": 7
				},
			]
		},
		"engine": {
			"type": "renderingcontext",
			"version": 2,
			"cameracontrollerdefinition": {
				"camera": camera,
				"fly": {
					"heightlocked": True,
					"rotationspeed": 1,
					"translationspeed": 1,
					"keymapping": {
						"backward": "KeyS",
						"forward": "KeyW",
						"up": "KeyR",
						"down": "KeyF",
						"left": "KeyA",
						"right": "KeyD",
						"shift": "ShiftLeft"
					}
				},
				"orbit": {
					"controllersensitivity": 1,
					"upconstraint": True
				},
				"currentcameramode": "orbit"
			},
			"cutplanesdefinition": {
				"type": "cutplanes",
				"cutplanes": []
			},
			"rendering": {
				"type": "renderingproperties",
				"antialiasing": True,
				"edgedetect": True,
				"patchborders": False,
				"background": "ground",
				"renderingmode": "default"
			}
		},
		"version": 19
	}
	layerValue = 0
	#----------------------------------Ghosted ---------------------------------#
	visibility_data = VisibilityInfo.get("data", {})
	if visibility_data["baseVisualState"] == 2:
		colorstate = "none"
		if visibility_data["baseColor"] != "#00000000":
			colorstate = "colored"
		layerWorkingSetId = "layer_ws_" + gen_uuid()
		hexcolor = visibility_data["baseColor"]
		colorDeci = argb_to_rgba_normalized(hexcolor)
		curr_layer = {
			"data": {
				"colorState": colorstate,
				"enabled": True,
				"ghosted": True,
				"name": "TransparencyLayer",
				"transformations": [],
				"visible": True,
				"workingSetId": layerWorkingSetId,
				"version": 3,
				"type": "layer"
			},
			"id": layerWorkingSetId
		}

		if colorstate == "colored":
			curr_layer = {
			"data": {
				"color": colorDeci,
				"colorState": colorstate,
				"enabled": True,
				"ghosted": True,
				"name": "TransparencyLayer",
				"transformations": [],
				"visible": True,
				"workingSetId": layerWorkingSetId,
				"version": 3,
				"type": "layer"
			},
			"id": layerWorkingSetId
		}

		layeruuid = gen_uuid()
		layer_Working_Set =	{
			"id": layerWorkingSetId,
			"type": "workingset",
			"filters": [],
			"dependencies": [
				{
					"op": "and",
					"id": configWsId
				}
			],
			"enabled": True,
			"retrieval": "geometric_and_part_instance_ids",
			"configurationids": [],
			"behavior": 7
		}

		context["dataSession"]["workingsets"].append(layer_Working_Set)
		lDataSessions = context["dataSession"]["workingsets"]

		global_Layer_Working_Set_Dependency = {
					"op": "or",
					"id": layerWorkingSetId
				}

		for dataSession in lDataSessions:
			if dataSession.get("id") == layersrWsId:
				dataSession["dependencies"].append(global_Layer_Working_Set_Dependency)
	
		context["app"]["layers"].append(curr_layer)
	# -------------------------------- LAYERS ----------------------------------#
	visibility_data = VisibilityInfo.get("data", {})
	visibility_list = visibility_data.get("list", [])
	if visibility_list:
		layer_id = visibility_list[0]

		layer_info = next(
			(d for d in data_contents if d.get("revinfo", {}).get("id") == layer_id),
			None
		)

		filters_list = layer_info.get("data", {}).get("filterset", {}).get("filters", [])
		for filter_obj in filters_list:
			if not filter_obj.get("data"):
				continue

			for inside in filter_obj.get("filters", []):
				if inside.get("type") == 10:
					continue
				boxMin = []
				boxMax = []
				if not filter_obj.get("filters", []):
					boxFilter = filter_obj["data"]
					if len(boxFilter) == 8:
						boxMin = boxFilter[0:3]
						boxMax = boxFilter[3:6]
				filter_data = inside.get("data")
				filter_Value = filter_data[0]
				layer_variables = filter_data[1:]
				layerValue += 1
				layerName = "layer_" + str(layerValue)
				layerWorkingSetId = "layer_ws_" + gen_uuid()
				curr_layer = {
					"data": {
						"colorState": "none",
						"enabled": True,
						"ghosted": False,
						"name": layerName,
						"transformations": [],
						"visible": True,
						"workingSetId": layerWorkingSetId,
						"version": 3,
						"type": "layer"
					},
					"id": layerWorkingSetId
				}

				context["app"]["layers"].append(curr_layer)
	
				global_Layer_Working_Set_Dependency = {
					"op": "or",
					"id": layerWorkingSetId
				}
	
				lDataSessions = context["dataSession"]["workingsets"]
				for dataSession in lDataSessions:
					if dataSession.get("id") == layersrWsId:
						dataSession["dependencies"].append(global_Layer_Working_Set_Dependency)

				operator = "and"
				layerValue += 1
				layeruuid = gen_uuid()
				if boxMax != []:
					layer_Working_Set =	{
						"id": layerWorkingSetId,
						"type": "workingset",
						"filters": [
							{
								"id": layeruuid,
								"enabled": True,
								"inverted": False,
								"operator": operator,
								"min": boxMin,
								"max": boxMax,
								"type": "box",
								"precision": 1,
								"overlap": False
							}
						],
						"dependencies": [
							{
								"op": "and",
								"id": configWsId
							}
						],
						"enabled": True,
						"retrieval": "geometric_and_part_instance_ids",
						"configurationids": [],
						"behavior": 7
					}
				else:
					layer_Working_Set =	{
						"id": layerWorkingSetId,
						"type": "workingset",
						"filters": [
							{
								"id": layeruuid,
								"enabled": True,
								"inverted": False,
								"operator": operator,
								"type": "attribute",
								"attribute": filter_Value,
								"containsValues": [],
								"exactValues": 
									layer_variables
								,
								"na": False
							}
						],
						"dependencies": [
							{
								"op": "and",
								"id": configWsId
							}
						],
						"enabled": True,
						"retrieval": "geometric_and_part_instance_ids",
						"configurationids": [],
						"behavior": 7
					}
	
				context["dataSession"]["workingsets"].append(layer_Working_Set)
	
	# -------------------------------- Colors ----------------------------------#
	colorisation_data = colorisationInfo.get("data", {})
	colorisation_list = colorisation_data.get("list",[])
 
	for colorisationID in colorisation_list:
		layerWorkingSetId = "color_layer_ws_" + gen_uuid()

		for data in data_contents:
			if data.get("revinfo", {}).get("id") == colorisationID:
				boxMin = []
				boxMax = []
				filters_list = data.get("data").get("filterset", {}).get("filters", [])
				for filter_obj in filters_list:
					if not filter_obj.get("data"):
						continue
					for inside in filter_obj.get("filters", []):
						if inside.get("type") == 10:
							continue
						
						filter_data = inside.get("data")
						filter_Value = filter_data[0]
						layer_variables = filter_data[1:]
					if not filter_obj.get("filters", []):
						boxFilter = filter_obj["data"]
						if len(boxFilter) == 8:
							boxMin = boxFilter[0:3]
							boxMax = boxFilter[3:6]

				filter_name = data["data"]["name"]
				hexcolor = data["data"]["color"]
				filter_colors[filter_name] = hexcolor
				colorDeci = hex_to_normalized_rgb(hexcolor)
				layerValue += 1
				layerName = "color_layer_" + filter_name + str(layerValue)
				curr_layer = {
					"data": {
						"color": colorDeci,
						"colorState": "colored",
						"enabled": True,
						"ghosted": False,
						"name": layerName,
						"transformations": [],
						"workingSetId": layerWorkingSetId,
						"version": 3,
						"type": "layer"
					},
					"id": layerWorkingSetId
				}
				if data["data"]["visualState"] == 2:
					curr_layer["data"]["ghosted"] = True
				context["app"]["layers"].append(curr_layer)
	
				global_Layer_Working_Set_Dependency = {
					"op": "or",
					"id": layerWorkingSetId
				}
	
				lDataSessions = context["dataSession"]["workingsets"]
				for dataSession in lDataSessions:
					if dataSession.get("id") == layersrWsId:
						dataSession["dependencies"].append(global_Layer_Working_Set_Dependency)
				operator = "and"
				layeruuid = gen_uuid()
				if boxMax != []:
					layer_Working_Set =	{
						"id": layerWorkingSetId,
						"type": "workingset",
						"filters": [
							{
								"id": layeruuid,
								"enabled": True,
								"inverted": False,
								"operator": operator,
								"min": boxMin,
								"max": boxMax,
								"type": "box",
								"precision": 1,
								"overlap": False
							}
						],
						"dependencies": [
							{
								"op": "and",
								"id": configWsId
							}
						],
						"enabled": True,
						"retrieval": "geometric_and_part_instance_ids",
						"configurationids": [],
						"behavior": 7
					}
				else:
					layer_Working_Set =	{
						"id": layerWorkingSetId,
						"type": "workingset",
						"filters": [
							{
								"id": layeruuid,
								"enabled": True,
								"inverted": False,
								"operator": operator,
								"type": "attribute",
								"attribute": filter_Value,
								"containsValues": [],
								"exactValues": 
									layer_variables
								,
								"na": False
							}
						],
						"dependencies": [
							{
								"op": "and",
								"id": configWsId
							}
						],
						"enabled": True,
						"retrieval": "geometric_and_part_instance_ids",
						"configurationids": [],
						"behavior": 7
					}
	
				context["dataSession"]["workingsets"].append(layer_Working_Set)

	# -------------------------------- CUTPLANES ----------------------------------#
	cutplanesList = cutPlanesInfo["data"]["list"]
	for cutPLane in cutplanesList:
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == cutPLane:
				cutPLaneMatrix = data["data"]["parameters"]
	
				cutplaneDefinition ={
					"enabled": True,
					"normal": [
						cutPLaneMatrix[0],
						cutPLaneMatrix[4],
						cutPLaneMatrix[8]
					],
					"group": 0,
					"point": [
						cutPLaneMatrix[3],
						cutPLaneMatrix[7],
						cutPLaneMatrix[11]
					]
				}
				context["engine"]["cutplanesdefinition"]["cutplanes"].append(cutplaneDefinition)
	return context

def hex_to_normalized_rgb(hex_color: str):
	hex_color = hex_color.lstrip('#')
	
	r = int(hex_color[0:2], 16) / 255
	g = int(hex_color[2:4], 16) / 255
	b = int(hex_color[4:6], 16) / 255
	
	return [r, g, b]

def argb_to_rgba_normalized(hexcolor):
	hexcolor = hexcolor.replace("0x", "").replace("#", "")
	
	if len(hexcolor) != 8:
		raise ValueError("Expected ARGB hex (8 characters)")
	r = int(hexcolor[2:4], 16) / 255
	g = int(hexcolor[4:6], 16) / 255
	b = int(hexcolor[6:8], 16) / 255

	# Normalize to 0–1
	return (r,g,b)
	
def prepareBinaryPreamble3DJI(assetHeader):

	# [4 bytes]  Magic "3DJI"
	# [2 bytes]  Version (uint16 LE)
	# [4 bytes]  Asset Header size
 
	version = 1
	assetHeaderLen = len(assetHeader)

	# Compute final buffer length
	final_length = 4 + 2 + 4 + assetHeaderLen
	buffer = bytearray(final_length)
	offset = 0

	# Magic number "3DJI"
	buffer[offset:offset+4] = b"3DJI"
	offset += 4

	# Version 
	struct.pack_into("<H", buffer, offset, version)
	offset += 2

	# JSON length
	struct.pack_into("<I", buffer, offset, assetHeaderLen)
	offset += 4

	# Add JSON bytes
	buffer[offset:offset+assetHeaderLen] = assetHeader
 
	return buffer

def	prepareBinaryContent(encodedJson, jsonToMigrate, dictThumbnails):

	# [4 bytes]  Total Content size (Thumbnails + json content)
	# [4 bytes]  Magic "KIWI"
	# [2 bytes]  Version (uint16 LE)
	# [4 bytes]  JSON content length (uint32 LE)
	# [n bytes]  JSON content payload length n
	# [1 byte]	 Bool for if there are thumbnails (always 1)
	# [4 bytes]  Amount of thumbnails
	# for each thumbnail we need the following
	# [4 bytes] Current asset size
	# [7 bytes] Format padded to 7 bytes
	# [n bytes]	Thumbnail raw data

	version = 2

	data_len = len(encodedJson)

	thumbnails_block = writeBinaryThumbnails(jsonToMigrate, dictThumbnails)

	# Size of everything after the 4-byte prefix
	# magic + version + json length + json + thumbnails
	total_size = 4 + 2 + 4 + data_len + len(thumbnails_block)

	# Create buffer for 4-byte size prefix + everything else
	buffer = bytearray(4 + total_size)
	offset = 0

	# Write 4-byte total size prefix
	struct.pack_into("<I", buffer, offset, total_size)
	offset += 4
	
	# Magic number "KIWI"
	buffer[offset:offset+4] = b"KIWI"
	offset += 4

	# Version 
	struct.pack_into("<H", buffer, offset, version)
	offset += 2

	# JSON length
	struct.pack_into("<I", buffer, offset, data_len)
	offset += 4

	#Add JSON Bytes
	buffer[offset:offset+data_len] = encodedJson
	

	# Add thumbnails bytes
	buffer[offset+data_len:offset+ data_len +len(thumbnails_block)] = thumbnails_block
	
	return buffer
 
def writeBinaryThumbnails(jsonToMigrate, dictThumbnails):

	data = json.loads(jsonToMigrate)

	thumbnails = dictThumbnails.copy()
	buffer = bytearray()
	offset = 0

	# Marker = 1
	buffer.append(1)
	offset += 1

	# Number of thumbnails
	buffer.extend(struct.pack("<I", len(thumbnails)))
	offset += 4

	# Remove the first thumbnail as deduced from the asset thumbnail
	if thumbnails:
		thumbnails.pop(next(iter(thumbnails)))
	
	for name, b64data in thumbnails.items():
		# decode base64 thumbnail data
		raw = base64.b64decode(b64data)
		base64Length = len(raw)

		# Write size
		buffer.extend(struct.pack("<I", base64Length))
		offset += 4

		# Extract format from filename
		fmt = name.split(".")[-1]

		# Write format chars
		fmt_bytes = fmt.encode("ascii")
		buffer.extend(fmt_bytes)
		offset += len(fmt_bytes)

		# Pad to 7 bytes
		padding = 7 - len(fmt_bytes)
		buffer.extend(b" " * padding)
		offset += padding

		# Write raw image data
		buffer.extend(raw)
		offset += base64Length
	
	return buffer

def prepareAssetThumbnail(encodedJson, dictThumbnail):
	
	# [4 bytes] Asset thumbnail size
	# [n bytes] Asset thumbnail raw data
 
	data = json.loads(encodedJson)

	thumbnail_data = None
	if dictThumbnail:
		# Get the first item in the dict as it should corespond to the asset thumbnail
		_, b64data = next(iter(dictThumbnail.items()))
		thumbnail_data = base64.b64decode(b64data)
	
	buffer = bytearray()
	if thumbnail_data:
		# Write size (4 bytes)
		buffer.extend(struct.pack("<I", len(thumbnail_data)))
		# Write raw image data
		buffer.extend(thumbnail_data)

	return buffer

def move_key_to_front(d, key_to_move):
	if key_to_move in d:
		# Remove the key-value pair
		value = d.pop(key_to_move)
		# Insert it at the front
		d = {key_to_move: value, **d}
	return d

def prepareThumbnails(jsonToMigrate):
		
	curthumbnails = {}
	resources = jsonToMigrate.get("resources", {})
	curthumbnails.update(resources)
	lSlide = []

	data_contents = jsonToMigrate.get("contents", {})
	for item in data_contents:
		if item.get("type") == "slide":
			lSlide.append(item)

	for slide in lSlide:
		cameraID = slide["data"]["camera"]
		for data in data_contents:
			itemRevInfo = data.get("revinfo")
			if itemRevInfo.get("id") == cameraID:
				thumbnailData = data.get("data")
				aceThumbnailID = thumbnailData.get("thumbnailId")
				break
		if aceThumbnailID != "":
			break

	if aceThumbnailID != "":
		for i, key in enumerate(curthumbnails):
			if key == aceThumbnailID:
				curthumbnails = move_key_to_front(curthumbnails, key)
				break 
	
	return curthumbnails

def writeFile(inputPath, outputPath, targetPrj, resizeMode):
	
	with open(inputPath, "r", encoding="utf-8") as f:
		content = f.read()


	json_part = content[content.index("{"):]
	jsonToMigrate = json.loads(json_part)
	
	#prepare my list of thumbnails
	thumbnails = {}
	thumbnails = prepareThumbnails(jsonToMigrate)
	
	migratedJson, assetHeader = migrate(jsonToMigrate, targetPrj, thumbnails, resizeMode)
 
	migratedJson_str = json.dumps(migratedJson, separators=(",", ":"))
	encodedJson = migratedJson_str.encode("utf-8")
 
	assetHeader_str = json.dumps(assetHeader, separators=(",", ":"))
	encodedassetHeader = assetHeader_str.encode("utf-8")
	
	#The following is the contents of the return of the functions, required for the import of presentations
	# [4 bytes]  Magic "3DJI"
	# [2 bytes]  Version (uint16 LE)
	# [4 bytes]  Asset Header size
 
	binaryPreamble3dji = prepareBinaryPreamble3DJI(encodedassetHeader)
	
	# [4 bytes]  Total Content size (Thumbnails + json content)
	# [4 bytes]  Magic "KIWI"
	# [2 bytes]  Version (uint16 LE)
	# [4 bytes]  JSON content length (uint32 LE)
	# [n bytes]  JSON content payload length n
	# [1 byte]   Bool for if there are thumbnails (always 1)
	# [4 bytes]  Amount of thumbnails
	# for each thumbnail we need the following
	# [4 bytes] Current asset size
	# [7 bytes] Format padded to 7 bytes
	# [n bytes]	Thumbnail raw data
 
	binaryContent = prepareBinaryContent(encodedJson, json_part, thumbnails)
	
	# [4 bytes] Asset thumbnail size
	# [n bytes] Asset thumbnail raw data
	
	assetThumbnail = prepareAssetThumbnail(json_part, thumbnails)

	output = inputPath.with_suffix(".kiwi")
	with open(outputPath, "wb") as f:
		f.write(binaryPreamble3dji)
		f.write(binaryContent)
		f.write(assetThumbnail)
	
	return output
	
def main():

	if len(sys.argv) not in (4, 5):
		print("Error: Wrong number of arguments.\n")
		print("Usage: script.py <ootFile Path> <outputfile.kiwi Path> <targetProject> [<resizeMode>]")
		sys.exit(1)

	ootFile = Path(sys.argv[1])	
	outputPath = Path(sys.argv[2])
	targetPrj = sys.argv[3]
	# Default resizeMode to True if not provided
	resizeMode = sys.argv[4] if len(sys.argv) > 4 else True
 
	if not outputPath.suffix == '.kiwi':
		print("Error: output file is of the wrong format, file must be of format -> .kiwi")
		print("Usage: script.py <ootFile.oot Path> <outputfile.kiwi Path> <targetProject> [<resizeMode>]")
		sys.exit(1)

	if not ootFile.exists():
		print(f"Error: Input file does not exist: {ootFile}")
		print("Usage: script.py <ootFile Path> <outputfile.kiwi Path> <targetProject> [<resizeMode>]")
		sys.exit(1)

	if not ootFile.suffix == '.oot':
		print(f"Error: Input is not of format .oot: {ootFile}")
		print("Usage: script.py <ootFile Path> <outputfile.kiwi Path> <targetProject> [<resizeMode>]")
		sys.exit(1)

	try:
		# Launch Migration Script
		output = writeFile(ootFile, outputPath, targetPrj, resizeMode)
		print(f"Migration complete: {output}")

	except Exception as e:
		traceback.print_exc() # prints full call stack
		print(f"Error during migration: {e}")
		sys.exit(1)


if __name__ == "__main__":
	main()
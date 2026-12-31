class_name ShoreRelax3D
extends RefCounted
## Rounds the painted board's coasts, banks and beaches. The mesher cuts the ground
## in sub-squares, so a shore turns in right angles; this lets every corner where
## two levels meet slide toward its neighbours, and hands the ground's shader how
## far each one slid. The mesh, the cell a pointer picks and the marks laid on the
## ground all keep the true grid.
##
## Node-free arithmetic over the mesher's own tops. The board's rim and the edge of
## a property's plinth never move: both have something square standing on them.

## Where the painted mesh has corners across one cell: the three sub-squares, each
## cut in two.
const CUTS: Array[float] = [0.0, 0.15, 0.3, 0.5, 0.7, 0.85]
const PER_CELL := 6
const PASSES := 7
const PULL := 0.5
## The furthest a corner slides, in cells, so ground a unit stands on stays ground.
const MOST := 0.17
## How much of a shore corner's slide its neighbours take up, ring by ring, so the
## squares beside it stretch rather than fold.
const FALLOFF: Array[float] = [0.55, 0.5]
const _AROUND: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]


## The slide of every lattice corner of `map`, as the two channels of a float
## texture the vertex shader fetches from.
static func texture_for(map: MapData) -> ImageTexture:
	var size := map.size() * PER_CELL + Vector2i.ONE
	var image := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGF)
	var slid := slides(map)
	for corner: Vector2i in slid:
		image.set_pixelv(corner, Color(slid[corner].x, slid[corner].y, 0.0))
	return ImageTexture.create_from_image(image)


## How far each lattice corner that moves at all slides, in cells.
static func slides(map: MapData) -> Dictionary[Vector2i, Vector2]:
	var links := _shore_links(map)
	var at: Dictionary[Vector2i, Vector2] = {}
	for corner: Vector2i in links:
		at[corner] = rest_of(corner)
	for _pass in PASSES:
		var moved := at.duplicate()
		for corner: Vector2i in links:
			var ends: Array = links[corner]
			if ends.size() != 2 or _held(map, corner):
				continue
			var middle: Vector2 = (at[ends[0]] + at[ends[1]]) * 0.5
			moved[corner] = at[corner].lerp(middle, PULL)
		at = moved
	var slid: Dictionary[Vector2i, Vector2] = {}
	for corner: Vector2i in at:
		var by := (at[corner] - rest_of(corner)).limit_length(MOST)
		if by.length() > 0.0005:
			slid[corner] = by
	return _carried(map, slid, links)


## Where a lattice corner stands before anything slides, in cells.
static func rest_of(corner: Vector2i) -> Vector2:
	return Vector2(_cut(corner.x), _cut(corner.y))


static func _cut(index: int) -> float:
	return floorf(float(index) / PER_CELL) + CUTS[posmod(index, PER_CELL)]


## Every corner on a line between two levels, and the corners it runs on to.
static func _shore_links(map: MapData) -> Dictionary[Vector2i, Array]:
	var levels := _levels(map)
	var size := map.size() * PER_CELL
	var links: Dictionary[Vector2i, Array] = {}
	for y in size.y:
		for x in size.x:
			var here := levels[y * size.x + x]
			if x > 0 and levels[y * size.x + x - 1] != here:
				_link(links, Vector2i(x, y), Vector2i(x, y + 1))
			if y > 0 and levels[(y - 1) * size.x + x] != here:
				_link(links, Vector2i(x, y), Vector2i(x + 1, y))
	return links


static func _link(links: Dictionary[Vector2i, Array], a: Vector2i, b: Vector2i) -> void:
	for pair: Array in [[a, b], [b, a]]:
		if not links.has(pair[0]):
			links[pair[0]] = []
		links[pair[0]].append(pair[1])


## The height of every small square, in thousandths, row-major.
static func _levels(map: MapData) -> PackedInt32Array:
	var size := map.size() * PER_CELL
	var levels := PackedInt32Array()
	levels.resize(size.x * size.y)
	for y in map.height:
		for x in map.width:
			var top := TerrainMesher3D.top_of(map, Vector2i(x, y))
			for j in PER_CELL:
				for i in PER_CELL:
					var level := roundi(top.height[floori(j / 2.0) * 3 + floori(i / 2.0)] * 1000.0)
					levels[(y * PER_CELL + j) * size.x + x * PER_CELL + i] = level
	return levels


static func _held(map: MapData, corner: Vector2i) -> bool:
	var size := map.size() * PER_CELL
	if corner.x <= 0 or corner.y <= 0 or corner.x >= size.x or corner.y >= size.y:
		return true
	for back: Vector2i in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(0, 1), Vector2i.ONE]:
		var cell := (corner - back) / PER_CELL
		var terrain := map.terrain_at(cell)
		if terrain.is_property or terrain.id == &"bridge":
			return true
	return false


## The slide with its falloff: each ring of corners round a moved one takes a share
## of its neighbours' mean.
static func _carried(
	map: MapData, slid: Dictionary[Vector2i, Vector2], links: Dictionary[Vector2i, Array]
) -> Dictionary[Vector2i, Vector2]:
	var out := slid.duplicate()
	var front: Array[Vector2i] = slid.keys()
	for share in FALLOFF:
		var ring: Dictionary[Vector2i, Vector2] = {}
		for corner in front:
			for step in _AROUND:
				var next := corner + step
				if out.has(next) or ring.has(next) or links.has(next) or _held(map, next):
					continue
				var sum := Vector2.ZERO
				for other in _AROUND:
					sum += out.get(next + other, Vector2.ZERO)
				ring[next] = sum / 2.0 * share
		out.merge(ring)
		front = ring.keys()
	return out

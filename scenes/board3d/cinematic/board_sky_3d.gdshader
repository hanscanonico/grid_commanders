// The sky a mood stands under. The board's water and enamel mirror it, and a
// lens low enough to see past the table sees the room the table is in: dark, warm
// and far out of focus. The cut-in stage stands outdoors and sees the sky itself.
shader_type sky;

#include "res://scenes/board3d/cinematic/cinematic_noise.gdshaderinc"

uniform vec3 top : source_color = vec3(0.18, 0.43, 0.77);
uniform vec3 horizon : source_color = vec3(0.73, 0.84, 0.93);
uniform vec3 sun_colour : source_color = vec3(1.0, 0.93, 0.84);
uniform bool indoors = true;

const vec3 ROOM_LOW = vec3(0.012, 0.011, 0.014);
const vec3 ROOM_HIGH = vec3(0.045, 0.036, 0.034);

vec3 outdoors(vec3 dir) {
	float rise = clamp(dir.y, 0.0, 1.0);
	vec3 col = mix(horizon, top, pow(rise, 0.55));
	if (LIGHT0_ENABLED) {
		float facing = max(dot(dir, LIGHT0_DIRECTION), 0.0);
		col += sun_colour * (pow(facing, 6.0) * 0.18 + pow(facing, 60.0) * 0.4);
		col += sun_colour * smoothstep(0.9993, 0.9997, facing) * 14.0;
	}
	if (dir.y > 0.01) {
		vec2 plane = dir.xz / (dir.y + 0.12) * 1.5;
		float thick = cine_fbm(plane + 40.0);
		float cover = smoothstep(0.66 - 0.36 * mood_cloud_cover, 0.95 - 0.36 * mood_cloud_cover, thick);
		float lit = clamp(0.75 + (thick - cine_fbm(plane + 40.25)) * 2.4, 0.35, 1.25);
		vec3 cloud = mix(horizon, vec3(1.0), 0.45) * lit;
		col = mix(col, cloud, cover * smoothstep(0.01, 0.22, dir.y) * 0.9);
	}
	return mix(col, horizon * 0.45, smoothstep(0.0, -0.25, dir.y));
}

// Lamps across a dark room, thrown right out of focus.
vec3 room(vec3 dir) {
	vec3 col = mix(ROOM_LOW, ROOM_HIGH, smoothstep(-0.3, 0.5, dir.y));
	vec2 at = vec2(atan(dir.x, dir.z) * 3.2, dir.y * 6.0);
	for (int layer = 0; layer < 2; layer++) {
		vec2 cell = floor(at);
		vec2 f = fract(at) - 0.5;
		float pick = cine_hash(cell + float(layer) * 31.0);
		if (pick > 0.6 && dir.y > -0.08) {
			vec2 off = vec2(cine_hash(cell + 3.0), cine_hash(cell + 9.0)) * 0.4 - 0.2;
			float size = 0.13 + 0.14 * cine_hash(cell + 5.0);
			float r = length(f - off);
			float disc = smoothstep(size, size * 0.86, r) * (0.7 + 0.3 * smoothstep(size * 0.6, size, r));
			vec3 tint = mix(vec3(1.0, 0.55, 0.22), vec3(1.0, 0.8, 0.55), cine_hash(cell + 7.0));
			col += tint * disc * 0.16;
		}
		at = at * 0.6 + 7.3;
	}
	return col;
}

void sky() {
	COLOR = (indoors && !AT_CUBEMAP_PASS) ? room(EYEDIR) : outdoors(EYEDIR);
}

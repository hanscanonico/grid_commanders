// The war room's table: walnut planks under worn varnish, lit in a pool about the
// board and falling away into the room.
shader_type spatial;

#include "res://scenes/board3d/cinematic/cinematic_noise.gdshaderinc"

uniform vec2 pool_centre = vec2(0.0);
uniform float pool_reach = 30.0;

const float PLANK = 3.4;
const vec3 DARK = vec3(0.02, 0.009, 0.005);
const vec3 MID = vec3(0.075, 0.034, 0.016);
const vec3 PALE = vec3(0.15, 0.072, 0.034);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// `value`, or its mean once a pixel is too coarse to hold `per_unit` waves of it.
float held(float value, float mean, float per_unit, float pixel) {
	return mix(value, mean, smoothstep(0.35, 1.0, per_unit * pixel));
}

void fragment() {
	vec2 p = world_pos.xz;
	float row = floor(p.y / PLANK);
	float run = p.x + cine_hash(vec2(row, 3.0)) * 40.0;
	float board = floor(run / 21.0);
	float seed = cine_hash(vec2(row, board));
	vec2 grain_at = vec2(run * 0.11 + seed * 50.0, p.y * 1.5 + seed * 30.0);
	float warp = cine_fbm(grain_at * vec2(1.0, 0.6)) * 2.6;
	float rings = 0.5 + 0.5 * sin((grain_at.y + warp) * 7.0);
	float pixel = max(fwidth(p.y), fwidth(p.x) * 0.1);
	float fibre = held(cine_noise(vec2(run * 2.4, p.y * 64.0)), 0.5, 64.0, pixel);
	float pores = held(smoothstep(0.62, 0.9, cine_noise(vec2(run * 5.0, p.y * 120.0))), 0.15, 120.0, pixel);
	rings = held(rings, 0.5, 6.0, pixel);
	float tone = rings * 0.5 + fibre * 0.32 + seed * 0.3;
	vec3 col = mix(DARK, MID, smoothstep(0.1, 0.6, tone));
	col = mix(col, PALE, smoothstep(0.6, 1.15, tone) * 0.7);
	col *= 1.0 - 0.4 * pores;
	float across = abs(fract(p.y / PLANK) - 0.5) * PLANK;
	float along = abs(fract(run / 21.0) - 0.5) * 21.0;
	float seam = max(smoothstep(PLANK * 0.5 - 0.035, PLANK * 0.5 - 0.008, across),
		smoothstep(10.5 - 0.035, 10.5 - 0.008, along));
	col *= 1.0 - 0.85 * seam;
	// Rubbed patches and old scratches in the varnish.
	float worn = cine_fbm(p * 0.35 + 12.0);
	float scratch = smoothstep(0.985, 1.0, cine_noise(vec2(p.x * 0.5 + p.y * 9.0, p.y * 0.4 - p.x * 7.0)));
	float height = -0.03 * seam - 0.0025 * pores + 0.0016 * fibre;
	NORMAL = cine_bump(NORMAL, VERTEX, height, 0.8);
	float away = length((p - pool_centre) / pool_reach);
	float pool = mix(1.0, 0.1, smoothstep(0.75, 2.1, away));
	ALBEDO = col * pool;
	ROUGHNESS = clamp(0.3 + 0.3 * worn + 0.25 * seam + 0.2 * scratch, 0.0, 1.0);
	SPECULAR = 0.45 * pool;
	AO = pool;
	AO_LIGHT_AFFECT = 0.6;
}

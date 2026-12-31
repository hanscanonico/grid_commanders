// The tray round the board: dark walnut run along each rail, and brass where the
// mesh says so.
shader_type spatial;

#include "res://scenes/board3d/cinematic/cinematic_noise.gdshaderinc"

const vec3 DARK = vec3(0.032, 0.014, 0.008);
const vec3 RED = vec3(0.125, 0.05, 0.025);
const vec3 BRASS = vec3(0.6, 0.36, 0.11);

varying vec3 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec2 run = vec2(at.x + at.z, at.y * 3.0 + at.x * 0.6 - at.z * 0.6);
	float grain = cine_fbm(run * vec2(0.8, 5.0));
	float fibre = cine_noise(run * vec2(3.0, 60.0));
	float worn = cine_fbm(at.xz * 2.3 + 5.0);
	if (COLOR.r > 0.5) {
		float spots = smoothstep(0.5, 0.85, cine_fbm(at.xz * 7.0 + at.y * 5.0));
		ALBEDO = BRASS * (0.92 - 0.35 * spots);
		METALLIC = 1.0;
		ROUGHNESS = 0.24 + 0.3 * spots + 0.12 * fibre;
	} else {
		ALBEDO = mix(DARK, RED, clamp(grain * 1.3 - 0.15 + 0.2 * fibre, 0.0, 1.0));
		ROUGHNESS = 0.26 + 0.25 * worn;
		SPECULAR = 0.5;
		NORMAL = cine_bump(NORMAL, VERTEX, 0.0012 * fibre, 0.8);
	}
}

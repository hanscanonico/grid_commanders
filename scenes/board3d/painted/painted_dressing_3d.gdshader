// The low dressing scattered on the grass: its mesh's own colours, and the
// board's fog over them like everything else.
shader_type spatial;
render_mode cull_disabled, specular_disabled;

uniform bool on_board = false;
uniform sampler2D fog_cells : filter_nearest, repeat_disable;
uniform vec2 map_cells = vec2(1.0);
// Grass bends to the wind; a pebble does not.
uniform float sway = 0.0;

varying vec3 world_pos;

#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
#include "res://scenes/board3d/cinematic/cinematic_noise.gdshaderinc"
#endif

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
	if (!OUTPUT_IS_SRGB) {
		COLOR.rgb = pow(COLOR.rgb, vec3(2.2));
	}
	if (sway > 0.0) {
		float lift = max(world_pos.y, 0.0);
		vec2 at = world_pos.xz;
		float gust = cine_noise(at * 0.55 - vec2(TIME * 0.55, TIME * 0.2) * mood_wind);
		float flutter = sin(TIME * 5.0 + at.x * 9.0 + at.y * 7.0) * 0.18;
		float lean = (gust * gust * 1.5 + flutter * gust) * mood_wind * lift * sway;
		vec3 push = vec3(lean, -lean * lean * 6.0, lean * 0.45);
		VERTEX += (inverse(MODEL_MATRIX) * vec4(push, 0.0)).xyz;
	}
#endif
}

void fragment() {
	vec3 col = COLOR.rgb;
#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
	if (sway > 0.0) {
		vec2 p = world_pos.xz;
		float dry = smoothstep(0.28, 0.72, cine_fbm(p * 0.42) * 0.75 + cine_fbm(p * 1.9 + 9.0) * 0.3);
		col *= mix(vec3(0.42, 0.66, 0.36), vec3(0.86, 0.78, 0.46), dry);
		BACKLIGHT = col * 0.35;
	}
	col *= cine_cloud_light(world_pos.xz, TIME) * mix(1.0, 0.75, mood_wet);
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
#endif
	if (on_board) {
		vec2 uv = world_pos.xz / map_cells;
		float inside = step(0.0, uv.x) * step(0.0, uv.y) * step(uv.x, 1.0) * step(uv.y, 1.0);
		float fogged = texture(fog_cells, uv).r * inside;
		col = mix(col, col * vec3(0.4, 0.43, 0.55), fogged);
	}
	ALBEDO = col;
	ROUGHNESS = 1.0;
}

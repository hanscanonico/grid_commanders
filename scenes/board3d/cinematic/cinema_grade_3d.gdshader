// The lens itself, over the 3D frame and under the HUD: corners a stop darker and
// a breath of film grain.
shader_type canvas_item;

uniform float vignette = 0.42;
uniform float grain = 0.022;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	vec2 out_by = (UV - 0.5) * vec2(1.05, 0.92);
	float dark = smoothstep(0.32, 0.82, length(out_by)) * vignette;
	float speck = (hash(FRAGCOORD.xy + fract(TIME) * 61.0) - 0.5) * grain;
	COLOR = vec4(vec3(max(speck, 0.0)), dark + abs(speck));
}

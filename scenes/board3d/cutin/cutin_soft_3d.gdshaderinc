// Shared by the cut-in's soft smoke and soft fire: smooth balls whose edge
// melts away with the angle to the lens, so a puff reads as a puff rather than
// a faceted rock. Colour and density are the vertex colour's, set per frame
// off the cut-in's clock; nothing here reads TIME.

// How sharply the edge falls off: higher is a smaller, harder core.
uniform float softness = 1.6;
// How much brighter the top of a puff is than its underside.
uniform float top_light = 0.0;
// How far past white the colour burns, for the glow to catch; 1 is as painted.
uniform float heat = 1.0;
// The cut-in's own clock, which the billows climb by.
uniform float clock = 0.0;

#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
varying vec3 stage_pos;

float soft_hash(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float soft_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(soft_hash(i), soft_hash(i + vec3(1.0, 0.0, 0.0)), f.x),
			mix(soft_hash(i + vec3(0.0, 1.0, 0.0)), soft_hash(i + vec3(1.0, 1.0, 0.0)), f.x), f.y),
		mix(mix(soft_hash(i + vec3(0.0, 0.0, 1.0)), soft_hash(i + vec3(1.0, 0.0, 1.0)), f.x),
			mix(soft_hash(i + vec3(0.0, 1.0, 1.0)), soft_hash(i + vec3(1.0)), f.x), f.y),
		f.z
	);
}

float billow(vec3 p) {
	float sum = 0.0;
	float gain = 0.55;
	for (int i = 0; i < 4; i++) {
		sum += gain * soft_noise(p);
		p = p.zxy * 2.07 + 5.3;
		gain *= 0.5;
	}
	return sum;
}
#endif

void vertex() {
#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
	stage_pos = VERTEX;
#endif
	if (!OUTPUT_IS_SRGB) {
		COLOR.rgb = mix(
			pow((COLOR.rgb + vec3(0.055)) * (1.0 / 1.055), vec3(2.4)),
			COLOR.rgb * (1.0 / 12.92),
			lessThan(COLOR.rgb, vec3(0.04045))
		);
	}
}

void fragment() {
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float up = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y, -1.0, 1.0);
	ALBEDO = COLOR.rgb * (1.0 - top_light * 0.5 + top_light * 0.5 * up);
	ALPHA = clamp(COLOR.a * pow(facing, softness), 0.0, 1.0);
#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
	float curl = billow(stage_pos * 3.4 - vec3(0.0, clock * 1.5, clock * 0.3));
	// The noise eats the ball from its rim in, so no edge is a circle.
	float body = facing * 1.25 - (1.0 - curl) * 0.85;
	float dense = smoothstep(0.0, mix(0.5, 0.34, top_light), body);
	float behind = texture(scene_depth, SCREEN_UV).r;
	vec4 at = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, behind, 1.0);
	float gap = VERTEX.z - at.z / at.w;
	ALPHA = clamp(COLOR.a * 1.35 * dense, 0.0, 1.0) * smoothstep(0.0, 0.22, gap);
	if (heat > 1.0) {
		// Fire: white where it is thickest, down through orange to a red skin.
		float core = smoothstep(0.3, 1.05, body) * mix(0.55, 1.0, curl);
		vec3 skin = COLOR.rgb * vec3(0.95, 0.3, 0.08);
		ALBEDO = mix(skin, COLOR.rgb * vec3(1.0, 0.9, 0.72), core) * mix(0.7, heat, core);
	} else {
		float relief = curl - billow(stage_pos * 3.4 - vec3(0.12, clock * 1.5 - 0.22, clock * 0.3 - 0.1));
		ALBEDO = COLOR.rgb * clamp(0.62 + 0.42 * up + relief * 2.6, 0.18, 1.5);
	}
#endif
}

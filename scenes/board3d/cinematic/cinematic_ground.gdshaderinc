// The board's ground and water as Forward+ draws them: water with a bed under it,
// a slope to its waves and foam on its shores, and ground with relief, wet sand,
// and puddles in the rain.

const vec3 DEEP_TINT = vec3(0.003, 0.045, 0.15);
const vec3 SHOAL_TINT = vec3(0.02, 0.3, 0.4);
// How fast each colour is lost to the water it passes through.
const vec3 ABSORB = vec3(6.5, 2.3, 1.6);

float wave_height(vec2 p, float calm, float time) {
	float speed = 0.35 + 0.25 * mood_wind;
	float broad = cine_noise(p * 0.9 + vec2(time * 0.16, time * 0.1) * speed);
	float mid = cine_noise(p * 2.6 + vec2(-time * 0.32, time * 0.24) * speed);
	float fine = cine_noise(p * 7.0 + vec2(time * 0.5, -time * 0.62) * speed);
	float ripple = cine_noise(p * 17.0 + vec2(-time * 0.9, -time * 0.7) * speed);
	return (broad * 0.5 * calm + mid * 0.24 * calm + fine * 0.085 + ripple * 0.026);
}

// Rings where raindrops land, as a height.
float rain_rings(vec2 p, float time) {
	float sum = 0.0;
	for (int layer = 0; layer < 2; layer++) {
		vec2 q = p * (5.0 + float(layer) * 2.3) + float(layer) * 11.7;
		vec2 cell = floor(q);
		float seed = cine_hash(cell);
		float age = fract(time * 1.1 + seed);
		vec2 centre = vec2(cine_hash(cell + 3.1), cine_hash(cell + 7.7)) * 0.5 + 0.25;
		float r = length(fract(q) - centre);
		sum += sin((r - age * 0.5) * 60.0) * smoothstep(0.06, 0.0, abs(r - age * 0.45)) * (1.0 - age);
	}
	return sum;
}

vec3 water_normal(vec2 p, float enclosed, float time) {
	float calm = mix(1.0, 0.45, smoothstep(0.35, 0.7, enclosed));
	const float STEP = 0.02;
	float here = wave_height(p, calm, time);
	float right = wave_height(p + vec2(STEP, 0.0), calm, time);
	float down = wave_height(p + vec2(0.0, STEP), calm, time);
	vec2 slope = vec2(right - here, down - here) / STEP * (0.1 + 0.045 * mood_wind);
	if (mood_wet > 0.05) {
		float ring = rain_rings(p, time);
		slope += vec2(rain_rings(p + vec2(STEP, 0.0), time) - ring, rain_rings(p + vec2(0.0, STEP), time) - ring)
			/ STEP * 0.006 * mood_wet;
	}
	return normalize(vec3(-slope.x, 1.0, -slope.y));
}

float caustics(vec2 p, float time) {
	vec2 q = p * 2.4;
	float a = abs(cine_noise(q + vec2(time * 0.35, time * 0.21)) - 0.5);
	float b = abs(cine_noise(q * 1.37 + vec2(-time * 0.27, time * 0.31) + 9.0) - 0.5);
	return pow(1.0 - min(a + b, 0.5) * 2.0, 5.0);
}

// `foam` comes back as how much of the surface is broken white water.
vec3 water_colour(
	sampler2D bed, vec2 p, float near_land, float enclosed, vec3 to_lens, vec3 normal, float time,
	out float foam
) {
	float shallow = smoothstep(0.03, 0.72, near_land);
	float river = smoothstep(0.45, 0.75, enclosed);
	float depth = mix(0.95, 0.05, shallow);
	depth = mix(depth, min(depth, 0.3), river * 0.6);
	// The bed as the bent ray finds it, further off the deeper it lies.
	vec2 bent = to_lens.xz / max(to_lens.y, 0.25) * depth * 0.32 + normal.xz * depth * 0.5;
	vec2 on_bed = p - bent;
	vec3 floor_col = texture(bed, on_bed / 2.1).rgb * vec3(0.92, 0.95, 0.82);
	floor_col *= 0.55 + 0.75 * cine_fbm(on_bed * 1.1);
	floor_col += vec3(0.9, 1.0, 0.85) * caustics(on_bed, time) * 0.3 * smoothstep(0.75, 0.15, depth);
	float path = depth * (1.0 + 0.5 / max(to_lens.y, 0.25));
	vec3 through = exp(-ABSORB * path);
	vec3 body = mix(DEEP_TINT, SHOAL_TINT, exp(-depth * 3.4));
	body *= 0.8 + 0.5 * cine_fbm(p * 0.3 + time * 0.012);
	vec3 col = floor_col * through + body * (1.0 - through);
	// Light through the thin top of a wave.
	col += SHOAL_TINT * clamp(length(normal.xz) * 0.9, 0.0, 0.3) * 0.3;

	float lace = cine_fbm(p * 7.0 + normal.xz * 2.0 + vec2(time * 0.05, -time * 0.04));
	float fine_lace = cine_noise(p * 26.0 + vec2(time * 0.2, time * 0.1));
	float breath = 0.5 + 0.5 * sin(time * 0.75 + cine_noise(p * 0.8) * 7.0);
	float wash = smoothstep(0.56 - 0.12 * breath, 0.86, near_land + (lace - 0.5) * 0.3);
	foam = wash * smoothstep(0.34, 0.62, lace * 0.65 + fine_lace * 0.4 + wash * 0.3) * mix(1.0, 0.45, river);
	// One line of surf walking in behind it, on open shores.
	float surf_at = fract(time * 0.085 + cine_noise(p * 0.45) * 0.8);
	float line = 1.0 - smoothstep(0.0, 0.05, abs(near_land - mix(0.16, 0.72, surf_at)));
	line *= sin(surf_at * 3.14159) * (1.0 - river) * smoothstep(0.4, 0.62, lace);
	foam = max(foam, line * 0.6);
	// White horses, when it blows.
	float crest = smoothstep(0.66, 0.8, cine_fbm(p * vec2(1.6, 3.2) + vec2(time * 0.3, time * 0.1)));
	crest *= smoothstep(0.45, 0.7, fine_lace * 0.5 + lace * 0.7);
	foam = max(foam, crest * clamp(mood_wind - 1.1, 0.0, 1.0) * 0.8 * (1.0 - river));
	return mix(col, vec3(0.86, 0.92, 0.93), clamp(foam, 0.0, 1.0));
}

void ground_detail(
	inout vec3 col, vec2 p, float paved, float sandy, float grassy, float bed, float shore, float time,
	inout float rough, inout float shine, inout vec3 normal, vec3 view_pos, inout float wet
) {
	float broad = cine_fbm(p * 0.42);
	float mid = cine_fbm(p * 1.9 + 9.0);
	// Meadow drifting from lush to straw, so a field is no one green.
	vec3 lush = col * vec3(0.5, 0.8, 0.44);
	vec3 straw = col * vec3(1.02, 0.94, 0.55);
	vec3 meadow = mix(lush, straw, smoothstep(0.28, 0.72, broad * 0.75 + mid * 0.3));
	col = mix(col, meadow, grassy);
	col *= mix(1.0, 0.78 + 0.45 * mid, 0.8);
	// A road lies a finger lower than the turf, with a worn verge on both.
	float edge = 4.0 * bed * (1.0 - bed);
	col = mix(col, col * vec3(1.05, 0.88, 0.62), grassy * smoothstep(0.0, 0.8, bed) * 0.8);
	col *= 1.0 - 0.32 * edge * paved;
	float light = dot(col, vec3(0.3, 0.6, 0.1));
	float height = light * 0.05 + mid * 0.018 - paved * 0.012;
	// Sand darkens and shines where the water has just been.
	float tide = 0.5 + 0.5 * sin(time * 0.75 + cine_noise(p * 0.8) * 7.0);
	float damp = sandy * smoothstep(0.94, 0.72 + 0.05 * tide, shore);
	col *= mix(vec3(1.0), vec3(0.6, 0.55, 0.5), damp);
	float ripples = sin((p.x * 0.6 + p.y) * 42.0 + cine_noise(p * 3.0) * 9.0) * 0.5 + 0.5;
	height += sandy * (1.0 - damp) * ripples * 0.004;
	rough = mix(0.95, 0.28, damp);
	shine = mix(0.2, 0.5, damp);
	// Rain: everything a shade darker, and water standing in the low places.
	float puddle = smoothstep(0.52, 0.6, cine_fbm(p * 1.4 + 31.0) + paved * 0.1 - grassy * 0.06);
	puddle *= mood_wet;
	col *= mix(1.0, 0.72, mood_wet);
	col = mix(col, col * 0.45, puddle);
	rough = mix(mix(rough, rough * 0.7, mood_wet), 0.06, puddle);
	shine = mix(shine, 0.5, puddle);
	height = mix(height, 0.0, puddle);
	wet = puddle;
	vec3 bumped = cine_bump(normal, view_pos, height, 0.75);
	if (puddle > 0.05) {
		bumped = cine_bump(bumped, view_pos, rain_rings(p, time) * 0.0012 * puddle, 0.8);
	}
	normal = bumped;
}

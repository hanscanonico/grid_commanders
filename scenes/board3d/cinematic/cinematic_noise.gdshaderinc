// What the Forward+ look's shaders share: noise, the weather the board is in, and
// the shadow of the clouds passing over it.

global uniform float mood_wind;
global uniform float mood_wet;
global uniform float mood_cloud_shadow;
global uniform float mood_cloud_cover;
global uniform float mood_lamps;

float cine_hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float cine_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	return mix(
		mix(cine_hash(i), cine_hash(i + vec2(1.0, 0.0)), u.x),
		mix(cine_hash(i + vec2(0.0, 1.0)), cine_hash(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float cine_fbm(vec2 p) {
	float sum = 0.0;
	float gain = 0.5;
	for (int i = 0; i < 4; i++) {
		sum += gain * cine_noise(p);
		p = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * p * 2.03 + 17.0;
		gain *= 0.5;
	}
	return sum;
}

// How much sun a cloud passing over leaves a point on the ground, 1 in the open.
float cine_cloud_light(vec2 at, float time) {
	vec2 p = at * 0.085 + vec2(time * 0.012, time * 0.007) * (0.6 + 0.4 * mood_wind);
	float cover = smoothstep(0.62 - 0.3 * mood_cloud_cover, 0.8 - 0.3 * mood_cloud_cover, cine_fbm(p));
	return 1.0 - mood_cloud_shadow * cover;
}

// A height's own slope on a surface, as a bumped normal: no baked map needed.
vec3 cine_bump(vec3 normal, vec3 view_pos, float height, float strength) {
	vec3 dx = dFdx(view_pos);
	vec3 dy = dFdy(view_pos);
	vec3 r1 = cross(dy, normal);
	vec3 r2 = cross(normal, dx);
	float det = dot(dx, r1);
	vec3 slope = sign(det) * (dFdx(height) * r1 + dFdy(height) * r2);
	return normalize(abs(det) * normal - strength * slope);
}

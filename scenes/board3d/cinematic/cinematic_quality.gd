class_name CinematicQuality
extends RefCounted
## What each Graphics tier spends, stated once: the viewport's sampling, the
## renderer's shared quality levels, and the environment's screen-space effects.

const SHADOW_ATLAS: Dictionary[StringName, int] = {
	RenderTier.LOW: 2048, RenderTier.MEDIUM: 4096, RenderTier.HIGH: 4096, RenderTier.ULTRA: 8192
}


## Sets the sampling and the shared levels. They belong to the process and the
## window rather than to one environment, so the board and the cut-in share them.
static func apply(viewport: Viewport, tier: StringName) -> void:
	var medium := RenderTier.at_least(tier, RenderTier.MEDIUM)
	var high := RenderTier.at_least(tier, RenderTier.HIGH)
	var ultra := tier == RenderTier.ULTRA
	viewport.msaa_3d = Viewport.MSAA_4X if medium else Viewport.MSAA_2X
	viewport.screen_space_aa = (
		Viewport.SCREEN_SPACE_AA_SMAA if high else Viewport.SCREEN_SPACE_AA_DISABLED
	)
	viewport.use_debanding = true
	viewport.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	viewport.scaling_3d_scale = 1.25 if ultra else 1.0
	RenderingServer.directional_shadow_atlas_set_size(SHADOW_ATLAS[RenderTier.known(tier)], true)
	RenderingServer.directional_soft_shadow_filter_set_quality(
		(
			RenderingServer.SHADOW_QUALITY_SOFT_ULTRA
			if ultra
			else (
				RenderingServer.SHADOW_QUALITY_SOFT_HIGH
				if high
				else RenderingServer.SHADOW_QUALITY_SOFT_LOW
			)
		)
	)
	RenderingServer.environment_set_ssao_quality(
		RenderingServer.ENV_SSAO_QUALITY_HIGH if ultra else RenderingServer.ENV_SSAO_QUALITY_MEDIUM,
		not ultra,
		0.5,
		2,
		50.0,
		300.0
	)
	RenderingServer.camera_attributes_set_dof_blur_quality(
		RenderingServer.DOF_BLUR_QUALITY_HIGH if high else RenderingServer.DOF_BLUR_QUALITY_LOW,
		true
	)
	RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(RenderingServer.DOF_BOKEH_CIRCLE)


## Turns an environment's effects on as far as `tier` goes.
static func dress(env: Environment, tier: StringName) -> void:
	var medium := RenderTier.at_least(tier, RenderTier.MEDIUM)
	var high := RenderTier.at_least(tier, RenderTier.HIGH)
	env.ssao_enabled = medium
	env.ssao_radius = 0.55
	env.ssao_intensity = 2.6
	env.ssao_power = 1.4
	env.ssao_light_affect = 0.18
	env.ssil_enabled = high
	env.ssil_radius = 2.2
	env.ssil_intensity = 1.1
	env.ssr_enabled = high
	env.ssr_max_steps = 48
	env.ssr_fade_in = 0.2
	env.ssr_fade_out = 1.5
	env.glow_enabled = medium
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.glow_intensity = 0.55
	env.glow_strength = 1.0
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.glow_hdr_scale = 1.6

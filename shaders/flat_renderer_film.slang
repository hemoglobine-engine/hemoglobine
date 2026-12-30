// What the film does with the light: the exposure, the colours that a game wants, the curve into the range of the screen, the dark corners and the grain.
// The colours and the curve go into a table of FILM_TABLE_SIZE steps for each of red, green and blue. So a pixel reads two places of it, however much there is to change. Without any change there is no table, and the pixel takes the neutral or soft-toe curve itself.
#include "camera.slang"
#include "catmull_rom.slang"
#include "flat_renderer_data.slang"
#include "flat_renderer_tone_curves.slang"
#include "fullscreen.slang"
#include "samplers.slang"

// The numbers follow `FilmPasses.draw` in modules/rendering/flat_renderer/film.blood.
[[vk::binding(0, 1)]] Texture2D<float4> lit_picture : register(t0);
[[vk::binding(1, 1)]] Texture2D<float4> spread_picture : register(t1);
[[vk::binding(2, 1)]] Texture2D<float4> measured_exposure : register(t2);
// The layers of the table stand side by side: red goes to the right inside of a layer, green goes down, and each layer has more blue than the one before it.
[[vk::binding(3, 1)]] Texture2D<float4> film_table : register(t3);

// The steps of the table are even in ACEScct (Academy, S-2016-001), a scale that follows the stops of the light and ends at 222.9. Its value for black is the first step.
static const float ACESCCT_BLACK = 0.0729055341958355;
[ForceInline] float3 to_acescct(float3 light) { return select(light <= 0.0078125, 10.5402377416545 * light + ACESCCT_BLACK, (log2(max(light, 1e-10)) + 9.72) / 17.52); }
[ForceInline] float3 from_acescct(float3 code) { return select(code <= 0.155251141552511, (code - ACESCCT_BLACK) / 10.5402377416545, exp2(code * 17.52 - 9.72)); }

// The answer of the three kinds of cones in the eye to linear sRGB (CIE, CAT02), and the way back.
[ForceInline] float3 to_cones(float3 c) { return float3(dot(c, float3(3.90405e-1, 5.49941e-1, 8.92632e-3)), dot(c, float3(7.08416e-2, 9.63172e-1, 1.35775e-3)), dot(c, float3(2.31082e-2, 1.28021e-1, 9.36245e-1))); }
[ForceInline] float3 from_cones(float3 c) { return float3(dot(c, float3(2.85847, -1.62879, -2.48910e-2)), dot(c, float3(-2.10182e-1, 1.15820, 3.24281e-4)), dot(c, float3(-4.18120e-2, -1.18169e-1, 1.06867))); }

// The order is that of Unity, "High Definition Render Pipeline", LutBuilder3D.compute.
[ForceInline] float3 graded(float3 color) {
    color = max(from_cones(to_cones(color) * grading.white_balance.xyz), 0.0);
    // The contrast turns around a grey of 0.18.
    const float MIDDLE_GRAY = 0.4135884;
    color = max(from_acescct((to_acescct(color) - MIDDLE_GRAY) * grading.contrast + MIDDLE_GRAY), 0.0);
    color = pow(max(color * grading.gain.xyz + grading.lift.xyz, 0.0), grading.inverse_gamma.xyz);
    return max(lerp(float3(dot(color, float3(0.2126, 0.7152, 0.0722))), color, grading.saturation), 0.0);
}

[ForceInline] float3 in_range(float3 color) { return grading.tone_curve == TONE_CURVE_AGX ? agx(color) : grading.tone_curve == TONE_CURVE_ACES ? aces(color) : grading.tone_curve == TONE_CURVE_SOFT_TOE ? soft_toe(color) : fits(color); }

// The table of a game, from a .cube file, where red changes fastest. It takes and gives what the screen gets.
[ForceInline] float3 in_color_table(float3 color) {
    int last = int(grading.color_table_size) - 1;
    float3 place = saturate((color - grading.domain_min.xyz) / (grading.domain_max.xyz - grading.domain_min.xyz)) * last;
    int3 low = min(int3(place), last - 1);
    float3 share = place - low, sum = 0;
    for (int i = 0; i < 8; i++) {
        int3 corner = int3(i & 1, i >> 1 & 1, i >> 2);
        float3 weight = lerp(1 - share, share, float3(corner));
        int3 row = low + corner;
        sum += color_table[row.x + (last + 1) * (row.y + (last + 1) * row.z)].rgb * weight.x * weight.y * weight.z;
    }
    return sum;
}

// It is a fullscreen pass, because a texture that a compute shader writes has no fixed number on Metal.
[shader("fragment")]
float4 film_table_fs(Full in) : SV_Target {
    uint2 pixel = uint2(in.at.xy);
    float3 step = float3(pixel.x % FILM_TABLE_SIZE, pixel.y, pixel.x / FILM_TABLE_SIZE);
    float3 color = to_srgb(in_range(graded(max(from_acescct(lerp(ACESCCT_BLACK, 1.0, step / (FILM_TABLE_SIZE - 1))), 0.0))));
    if (grading.color_table_size > 1) color = in_color_table(color);
    return float4(color, 1);
}

[ForceInline] float3 in_film_table(float3 light) {
    float3 place = saturate((to_acescct(light) - ACESCCT_BLACK) / (1 - ACESCCT_BLACK)) * (FILM_TABLE_SIZE - 1);
    float layer = min(floor(place.b), FILM_TABLE_SIZE - 2.0);
    float2 uv = float2((layer + (place.r + 0.5) / FILM_TABLE_SIZE) / FILM_TABLE_SIZE, (place.g + 0.5) / FILM_TABLE_SIZE);
    return lerp(sample_linear(film_table, uv).rgb, sample_linear(film_table, uv + float2(1.0 / FILM_TABLE_SIZE, 0)).rgb, place.b - layer);
}

// The light in the size of the output, with the filter that the game chose.
[ForceInline] float3 upscaled_light(float2 uv, float2 size) {
    if (film.upscale_filter != UPSCALE_SOFT && film.upscale_filter != UPSCALE_SHARPENED) return grown(lit_picture, uv);
    float3 soft = sample_linear(lit_picture, uv).rgb;
    if (film.upscale_filter == UPSCALE_SOFT) return soft;
    // The neighbours lie one pixel of the smaller picture away. The two shares are those of 96Ems, "SANG", gpu_wgsl_post.blood, `fs_downsample_sharp`. The light has no upper limit here, because the exposure and the curve of the film come later.
    float2 texel = 1 / size;
    float3 neighbours = sample_linear(lit_picture, uv + float2(0, -texel.y)).rgb + sample_linear(lit_picture, uv + float2(0, texel.y)).rgb
                      + sample_linear(lit_picture, uv + float2(-texel.x, 0)).rgb + sample_linear(lit_picture, uv + float2(texel.x, 0)).rgb;
    return max(soft * 1.36 - neighbours * 0.09, 0.0);
}

// The light that falls on the film.
[ForceInline] float3 exposed_light(float2 pixel) {
    float2 uv = pixel * output_size.zw;
    uint width, height;
    // After the antialiasing the picture can be larger than the targets of the surfaces.
    lit_picture.GetDimensions(width, height);
    float3 c = all(output_size.xy == float2(width, height)) ? lit_picture[uint2(pixel)].rgb : upscaled_light(uv, float2(width, height));
    c = lerp(c, sample_linear(spread_picture, uv).rgb, settings.spread_share) * settings.exposure * measured_exposure[uint2(0)].r;
    if (film.vignette > 0) {
        // The light falls with the fourth power of the cosine of its angle. A corner lies at the square root of 2, for each shape of the picture (Epic Games, "Unreal Engine" 4, PostProcessCommon.ush, `ComputeVignetteMask`).
        float2 place = (uv * 2 - 1) * float2(output_size.x * output_size.w, 1) * film.vignette;
        place *= sqrt(2 / (1 + output_size.x * output_size.w * output_size.x * output_size.w));
        float fall = 1 / (1 + dot(place, place));
        c *= fall * fall;
    }
    return c;
}

// Film shows its grain most in the dark parts (Unity, "Post Processing Stack" 2, Uber.shader, with its usual share of 0.8).
[ForceInline] float3 with_grain(float3 color, float2 pixel) {
    if (film.grain <= 0) return color;
    // A grain is one pixel of a picture with 1080 rows. No source.
    float2 cell = floor(pixel / max(round(output_size.y / 1080), 1.0)) + film.grain_shift;
    float noise = hash21(cell) - hash21(cell + float2(47, 113));
    return color * (1 + noise * film.grain * (1 - 0.8 * sqrt(dot(saturate(color), float3(0.2126, 0.7152, 0.0722)))));
}

// The order in which the pixels of a square of 4 x 4 go to the next step (Bayer, "An Optimum Method for Two-Level Rendition of Continuous-Tone Pictures", 1973).
static const float DITHER_RANKS[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };

[ForceInline] float3 in_levels(float3 color, float2 pixel) {
    uint2 cell = uint2(pixel) % 4;
    float steps = film.color_levels - 1, offset = film.ordered_dither * ((DITHER_RANKS[cell.y * 4 + cell.x] + 0.5) / 16 - 0.5);
    return saturate(floor(color * steps + 0.5 + offset) / steps);
}

[ForceInline] float4 on_screen(float3 color, float2 pixel) {
    color = with_grain(color, pixel);
    if (film.color_levels > 0) return float4(in_levels(color, pixel), 1);
    // Sum two centred uniforms. Use the grain's decorrelation offset but
    // stay on the output pixel grid, independent of the film clock.
    float noise = (hash21(pixel) - 0.5) + (hash21(pixel + float2(47, 113)) - 0.5);
    return float4(color + noise * (film.dither_strength / 255), 1);
}

[ForceInline] float3 direct_curve(float3 light) { return film.tone_curve == TONE_CURVE_SOFT_TOE ? soft_toe(light) : fits(light); }

[shader("fragment")]
float4 show_fs(Full in) : SV_Target { return on_screen(to_srgb(direct_curve(exposed_light(in.at.xy))), in.at.xy); }

[shader("fragment")]
float4 show_graded_fs(Full in) : SV_Target { return on_screen(in_film_table(exposed_light(in.at.xy)), in.at.xy); }

// Use the film for the colour, including its table, grain and display effects.
// Exposed light still distinguishes intensities that the SDR shoulder merges.
// Reinhard on the excess above paper, scaled to the available extra range:
// at zero excess the gain is one, at infinity it tends to headroom.
[ForceInline] float highlight_gain(float3 light) {
    float room = film.display.y - 1;
    float excess = max(max(light.r, max(light.g, light.b)) - 1, 0.0);
    return room > 0 ? 1 + room * (excess / (room + excess)) : 1;
}

[ForceInline] float4 linear_color(float3 color, float gain, float2 pixel) {
    float3 base = to_linear(saturate(on_screen(color, pixel).rgb));
    return float4(base * gain * film.display.x, 1);
}

[ForceInline] float4 linear_output(float3 light, float3 color, float2 pixel) { return linear_color(color, highlight_gain(light), pixel); }

[shader("fragment")]
float4 show_linear_fs(Full in) : SV_Target {
    float3 light = exposed_light(in.at.xy);
    return linear_output(light, to_srgb(direct_curve(light)), in.at.xy);
}

[shader("fragment")]
float4 show_graded_linear_fs(Full in) : SV_Target {
    float3 light = exposed_light(in.at.xy);
    return linear_output(light, in_film_table(light), in.at.xy);
}

// With FXAA the last step has two halves. The first gives the colours without noise, and the gain of an HDR screen in the alpha. The second adds the noise to the picture with smooth edges, which stands in the place of the light.
[shader("fragment")]
float4 film_colors_fs(Full in) : SV_Target {
    float3 light = exposed_light(in.at.xy);
    return float4(to_srgb(direct_curve(light)), highlight_gain(light));
}

[shader("fragment")]
float4 film_graded_colors_fs(Full in) : SV_Target {
    float3 light = exposed_light(in.at.xy);
    return float4(in_film_table(light), highlight_gain(light));
}

[shader("fragment")]
float4 film_noise_fs(Full in) : SV_Target { return on_screen(lit_picture[uint2(in.at.xy)].rgb, in.at.xy); }

[shader("fragment")]
float4 film_noise_linear_fs(Full in) : SV_Target {
    float4 color = lit_picture[uint2(in.at.xy)];
    return linear_color(color.rgb, color.a, in.at.xy);
}

// A linear inspection target uses 1 for paper. The uncompressed original
// remains available separately, including all values above paper.
[shader("fragment")]
float4 preview_linear_fs(Full in) : SV_Target {
    return float4(to_srgb(fits(lit_picture[uint2(in.at.xy)].rgb)), 1);
}

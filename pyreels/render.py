"""HDR renderer. Input is a stream of draw records, independent of the scene provider."""
import math
import numpy as np
import moderngl
from .shaders import ShaderLibrary
def perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    m = np.zeros((4, 4), dtype="f4")
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def ortho(left, right, bottom, top, near, far):
    m = np.eye(4, dtype="f4")
    m[0, 0] = 2.0 / (right - left)
    m[1, 1] = 2.0 / (top - bottom)
    m[2, 2] = -2.0 / (far - near)
    m[0, 3] = -(right + left) / (right - left)
    m[1, 3] = -(top + bottom) / (top - bottom)
    m[2, 3] = -(far + near) / (far - near)
    return m


def look_at(eye, target, up=(0.0, 1.0, 0.0)):
    eye = np.array(eye, dtype="f4")
    target = np.array(target, dtype="f4")
    up = np.array(up, dtype="f4")
    f = target - eye
    fn = np.linalg.norm(f)
    f = f / (fn if fn > 1e-6 else 1.0)
    s = np.cross(f, up)
    sn = np.linalg.norm(s)
    if sn < 1e-6:
        s = np.cross(f, np.array([0.0, 0.0, 1.0], dtype="f4"))
        sn = np.linalg.norm(s)
    s = s / max(sn, 1e-6)
    u = np.cross(s, f)
    m = np.eye(4, dtype="f4")
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    m[0, 3] = -np.dot(s, eye)
    m[1, 3] = -np.dot(u, eye)
    m[2, 3] = np.dot(f, eye)
    return m


def to_gl(m):
    return np.ascontiguousarray(m.T, dtype="f4").tobytes()


# ---------------------------------------------------------------------------
class Renderer:
    def __init__(self, width=1080, height=1920, shadow_size=2048, shaders=None):
        self.shaders=shaders or ShaderLibrary()
        self.width = width
        self.height = height
        self.shadow_size = shadow_size

        import sys
        self.ctx = moderngl.create_standalone_context(require=330,**({'backend':'egl'} if sys.platform.startswith('linux') else {}))
        print(f"OpenGL {type(self).__name__} (PBR+SSAO+DoF+Volumetrics): {self.ctx.info['GL_RENDERER']}")

        self.prog_sky = self.ctx.program(vertex_shader=self.shaders("sky_vert"), fragment_shader=self.shaders("sky_frag"))
        self.prog_shadow = self.ctx.program(vertex_shader=self.shaders("shadow_vert"), fragment_shader=self.shaders("shadow_frag"))
        self.prog_main = self.ctx.program(vertex_shader=self.shaders("main_vert"), fragment_shader=self.shaders("main_shader"))
        self.prog_bloom = self.ctx.program(vertex_shader=self.shaders("post_vert"), fragment_shader=self.shaders("bloom_frag"))
        self.prog_post = self.ctx.program(vertex_shader=self.shaders("post_vert"), fragment_shader=self.shaders("post_shader"))

        quad = np.array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1], dtype="f4")
        self.quad_vbo = self.ctx.buffer(quad.tobytes())
        self.vao_sky = self.ctx.simple_vertex_array(self.prog_sky, self.quad_vbo, "in_pos")
        self.vao_bloom = self.ctx.simple_vertex_array(self.prog_bloom, self.quad_vbo, "in_pos")
        self.vao_post = self.ctx.simple_vertex_array(self.prog_post, self.quad_vbo, "in_pos")

        # 4x MSAA HDR Scene FBO (RGBA16F -> RGB = HDR radiance, A = linear depth!)
        self.msaa_color = self.ctx.renderbuffer((width, height), components=4, samples=4, dtype="f2")
        self.msaa_depth = self.ctx.depth_renderbuffer((width, height), samples=4)
        self.fbo_msaa = self.ctx.framebuffer([self.msaa_color], self.msaa_depth)

        self.scene_tex = self.ctx.texture((width, height), 4, dtype="f2")
        self.scene_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.scene_tex.repeat_x = False
        self.scene_tex.repeat_y = False
        self.fbo_resolve = self.ctx.framebuffer([self.scene_tex])

        # Planar Reflection FBO (half resolution)
        rw, rh = max(1, width // 2), max(1, height // 2)
        self.refl_tex = self.ctx.texture((rw, rh), 4, dtype="f2")
        self.refl_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.refl_tex.repeat_x = False
        self.refl_tex.repeat_y = False
        self.refl_depth = self.ctx.depth_renderbuffer((rw, rh))
        self.fbo_refl = self.ctx.framebuffer([self.refl_tex], self.refl_depth)

        # Dual-Pass Bloom FBOs
        bw, bh = max(1, width // 4), max(1, height // 4)
        self.bloom_tex1 = self.ctx.texture((bw, bh), 4, dtype="f2")
        self.bloom_tex2 = self.ctx.texture((bw, bh), 4, dtype="f2")
        for t in (self.bloom_tex1, self.bloom_tex2):
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = False
            t.repeat_y = False
        self.fbo_bloom1 = self.ctx.framebuffer([self.bloom_tex1])
        self.fbo_bloom2 = self.ctx.framebuffer([self.bloom_tex2])

        # Final 8-bit Output FBO
        self.out_tex = self.ctx.texture((width, height), 4, dtype="f1")
        self.fbo_out = self.ctx.framebuffer([self.out_tex])

        # 2048x2048 Shadow Map FBO
        self.shadow_tex = self.ctx.depth_texture((shadow_size, shadow_size))
        self.shadow_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.shadow_tex.repeat_x = False
        self.shadow_tex.repeat_y = False
        self.fbo_shadow = self.ctx.framebuffer(depth_attachment=self.shadow_tex)

        self.meshes = {}
        self.textures = {}
        self.white_tex = self.ctx.texture((2, 2), 4, bytes([255] * 16))

        self.shadow_tex.compare_func=''
        self.wide=self.ctx.depth_texture((shadow_size,shadow_size))
        self.wide.compare_func=''
        self.wide.repeat_x=self.wide.repeat_y=False
        self.far_fb=self.ctx.framebuffer(depth_attachment=self.wide)
        from .passes import Clusters
        self.clusters=Clusters(self.ctx)
        self.ibl=None
        self.aov=None
        self._load_static_uniforms()
        for name,index in [('wide_map',3),('lights',4),('clusters',5),('ibl',6)]:
            self.prog_main[name].value=index

    def update_mesh(self,key,verts):
        if key not in self.meshes:return self.register_mesh(key,verts)
        vbo,_,_,count=self.meshes[key]
        if count!=len(verts):raise ValueError('Mesh topology changed for '+key)
        vbo.write(np.ascontiguousarray(verts,'f4').tobytes())

    def environment(self,path):
        import cv2
        data=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
        if data is None or data.dtype!=np.float32:raise ValueError('Expected a linear lat-long HDR image')
        if self.ibl is not None:self.ibl.release()
        self.ibl=self.ctx.texture((data.shape[1],data.shape[0]),3,np.ascontiguousarray(data[:,:,2::-1]).tobytes(),dtype='f4')
        self.ibl.repeat_y=False
        self.ibl.build_mipmaps()

    def passes(self,objects,camera):
        from .passes import Buffers
        if self.aov is None:self.aov=Buffers(self)
        proj=perspective(camera.get('fov',46),self.width/self.height,.14,240.)
        view=look_at(np.asarray(camera['eye'],'f4'),np.asarray(camera['target'],'f4'),camera.get('up',(0,1,0)))
        return self.aov.draw(objects,proj,view)


    def _load_static_uniforms(self):
        self.prog_main["u_tex"].value = 0
        self.prog_main["u_shadow_map"].value = 1
        self.prog_main["u_floor_refl"].value = 2
        self.prog_bloom["u_tex"].value = 0
        self.prog_post["u_scene"].value = 0
        self.prog_post["u_bloom"].value = 1

    def register_mesh(self, name, verts):
        verts = np.ascontiguousarray(verts, dtype="f4")
        vbo = self.ctx.buffer(verts.tobytes())
        vao_main = self.ctx.vertex_array(self.prog_main, [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv")])
        vao_shadow = self.ctx.vertex_array(self.prog_shadow, [(vbo, "3f 20x", "in_pos")])
        self.meshes[name] = (vbo, vao_main, vao_shadow, len(verts))

    def register_texture_pil(self, name, img):
        img = img.convert("RGBA")
        tex = self.ctx.texture(img.size, 4, img.tobytes())
        tex.build_mipmaps()
        tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.textures[name] = tex

    def _draw_objects(self, objects, proj_bytes, view_bytes, light_vp_bytes, cam_pos, is_refl=False, pass_alpha=False):
        self.prog_main["u_proj"].write(proj_bytes)
        self.prog_main["u_view"].write(view_bytes)
        self.prog_main["u_light_vp"].write(light_vp_bytes)
        self.prog_main["u_cam_pos"].value = tuple(float(v) for v in cam_pos)
        self.prog_main["u_is_refl_pass"].value = 1 if is_refl else 0

        for obj in objects:
            alpha = float(obj.get("alpha", 1.0))
            if pass_alpha:
                if alpha >= 0.99:
                    continue
            else:
                if alpha < 0.99:
                    continue
            if is_refl and obj.get("surface", 0) in (23, 27):
                continue
            _, vao_main, _, _ = self.meshes[obj["mesh"]]
            self.prog_main["u_model"].write(to_gl(obj["model"]))
            self.prog_main["u_color"].value = tuple(obj["color"])
            self.prog_main["u_roughness"].value = float(obj.get("roughness", 0.55))
            self.prog_main["u_metallic"].value = float(obj.get("metallic", 0.0))
            self.prog_main["u_emission"].value = float(obj.get("emission", 0.0))
            self.prog_main["u_alpha"].value = alpha
            self.prog_main["u_surface"].value = int(obj.get("surface", 0))
            tex_name = obj.get("texture")
            if tex_name and tex_name in self.textures:
                self.textures[tex_name].use(0)
                self.prog_main["u_use_tex"].value = 1
            else:
                self.white_tex.use(0)
                self.prog_main["u_use_tex"].value = 0
            vao_main.render(moderngl.TRIANGLES)

    def render_frame(self, objects, cam_cfg, style, post_cfg, time_s=0.0, read=True):
        shadows=[o['anchor'] for o in objects if 'anchor' in o][:8]
        self.prog_main['anchors'].value=shadows+[(0.,0.,0.,0.)]*(8-len(shadows))
        self.prog_main["u_toon"].value=float(post_cfg.get("toon",0))
        eye = np.array(cam_cfg["eye"], dtype="f4")
        target = np.array(cam_cfg["target"], dtype="f4")
        up = np.array(cam_cfg.get("up", (0.0, 1.0, 0.0)), dtype="f4")
        fov = float(cam_cfg.get("fov", 46.0))
        aspect = self.width / float(self.height)

        proj = perspective(fov, aspect, 0.14, 240.0)
        if 'jitter' in post_cfg:
            proj[:2,2]+=2*np.asarray(post_cfg['jitter'])/[self.width,self.height]
        view = look_at(eye, target, up)

        ldir = np.array(style["light_dir"], dtype="f4")
        ldir = ldir / max(np.linalg.norm(ldir), 1e-6)
        sc = np.array(style.get("shadow_center", (0.0, 2.0, 0.0)), dtype="f4")
        span = float(style.get("shadow_span", 22.0))
        l_eye = sc - ldir * 42.0
        l_view = look_at(l_eye, sc, (0.0, 1.0, 0.0) if abs(ldir[1]) < 0.96 else (0.0, 0.0, 1.0))
        l_proj = ortho(-span, span, -span, span, 2.0, 110.0)
        light_vp = l_proj @ l_view
        light_vp_bytes = to_gl(light_vp)

        # ------------------------------------------------------------------
        # 1. SHADOW MAP PASS (opaque casters only)
        # ------------------------------------------------------------------
        split=float(style.get('cascade',max(5.,float(np.linalg.norm(eye-target))+2.)))
        wide=ortho(-span*4,span*4,-span*4,span*4,1.,180.)@l_view
        self.prog_main['wide_vp'].write(to_gl(wide))
        self.prog_main['split_z'].value=split
        for fb,matrix in ((self.fbo_shadow,light_vp),(self.far_fb,wide)):
            fb.use()
            self.ctx.viewport = (0, 0, self.shadow_size, self.shadow_size)
            self.ctx.clear(depth=1.0)
            self.ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
            self.ctx.disable(moderngl.BLEND)
            self.ctx.front_face = "ccw"
            self.ctx.cull_face = "front"
            self.prog_shadow["u_light_vp"].write(to_gl(matrix))
            for obj in objects:
                if obj.get("no_shadow", False) or obj.get("emission", 0.0) > 0.8 or obj.get("alpha", 1.0) < 0.99:
                    continue
                _, _, vao_sh, _ = self.meshes[obj["mesh"]]
                self.prog_shadow["u_model"].write(to_gl(obj["model"]))
                vao_sh.render(moderngl.TRIANGLES)
            self.ctx.cull_face = "back"
    
        # Upload shared lighting & 8 point lights
        self.prog_main["u_light_dir"].value = tuple(float(v) for v in ldir)
        self.prog_main["u_light_color"].value = tuple(style["light_color"])
        self.prog_main["u_sky_ambient"].value = tuple(style["sky_ambient"])
        self.prog_main["u_ground_ambient"].value = tuple(style["ground_ambient"])
        self.prog_main["u_rim_color"].value = tuple(style["rim_color"])
        self.prog_main["u_fog_color"].value = tuple(style.get("fog_color", style["sky_horizon"]))
        self.prog_main["u_fog_density"].value = float(style.get("fog_density", 0.008))
        self.prog_main["u_time"].value = float(time_s)

        self.wide.use(3)
        (self.ibl or self.white_tex).use(6)
        self.prog_main['ibl_weight'].value=float(style.get('ibl',1.)) if self.ibl else 0.
        self.clusters.build(style,view,proj)
        self.shadow_tex.use(1)

        # ------------------------------------------------------------------
        # 2. PLANAR FLOOR REFLECTION PASS (when reflective floor present)
        # ------------------------------------------------------------------
        has_puddle_floor = any(o.get("surface", 0) in (23, 27) for o in objects)
        if has_puddle_floor:
            rw, rh = self.refl_tex.size
            self.fbo_refl.use()
            self.ctx.viewport = (0, 0, rw, rh)
            self.ctx.clear(0.0, 0.0, 0.0, 1.0, depth=1.0)
            self.ctx.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE | moderngl.BLEND)
            self._draw_sky(style, time_s)
            self.ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
            self.ctx.front_face = "cw"
            refl_eye = np.array([eye[0], -eye[1], eye[2]], dtype="f4")
            refl_tgt = np.array([target[0], -target[1], target[2]], dtype="f4")
            refl_view = look_at(refl_eye, refl_tgt, up)
            flip_y = np.diag([1.0, -1.0, 1.0, 1.0]).astype("f4")
            refl_proj = flip_y @ proj
            self.prog_main["u_resolution"].value = (float(rw), float(rh))
            self.clusters.build(style,refl_view,refl_proj)
            self.white_tex.use(2)
            self._draw_objects(objects, to_gl(refl_proj), to_gl(refl_view), light_vp_bytes, refl_eye, is_refl=True, pass_alpha=False)
            self.ctx.front_face = "ccw"

        # ------------------------------------------------------------------
        # 3. MAIN 4x MSAA HDR SCENE PASS (Opaque -> Translucent Volumetrics!)
        # ------------------------------------------------------------------
        self.fbo_msaa.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        self.ctx.clear(0.0, 0.0, 0.0, 1.0, depth=1.0)
        self.ctx.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE | moderngl.BLEND)
        self._draw_sky(style, time_s)

        self.ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        self.ctx.front_face = "ccw"
        self.ctx.cull_face = "back"
        self.prog_main["u_resolution"].value = (float(self.width), float(self.height))
        if has_puddle_floor:self.clusters.build(style,view,proj)
        self.refl_tex.use(2)
        proj_bytes = to_gl(proj)
        view_bytes = to_gl(view)

        # 3a. Opaque geometry pass
        self._draw_objects(objects, proj_bytes, view_bytes, light_vp_bytes, eye, is_refl=False, pass_alpha=False)

        # 3b. Translucent volumetric searchlight cones, scan beams & holograms pass!
        if any(o.get("alpha", 1.0) < 0.99 for o in objects):
            self.ctx.enable(moderngl.BLEND)
            self.ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE)  # Additive volumetric light cones!
            self.fbo_msaa.depth_mask = False
            self.ctx.disable(moderngl.CULL_FACE)
            self._draw_objects(objects, proj_bytes, view_bytes, light_vp_bytes, eye, is_refl=False, pass_alpha=True)
            self.fbo_msaa.depth_mask = True
            self.ctx.enable(moderngl.CULL_FACE)
            self.ctx.disable(moderngl.BLEND)

        self.ctx.copy_framebuffer(self.fbo_resolve, self.fbo_msaa)

        # ------------------------------------------------------------------
        # 4. DUAL-PASS BLOOM
        # ------------------------------------------------------------------
        self.ctx.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE | moderngl.BLEND)
        bw, bh = self.bloom_tex1.size
        self.ctx.viewport = (0, 0, bw, bh)
        self.fbo_bloom1.use()
        self.scene_tex.use(0)
        self.prog_bloom["u_extract"].value = 1
        self.prog_bloom["u_dir"].value = (1.0, 0.0)
        self.vao_bloom.render(moderngl.TRIANGLES)

        self.prog_bloom["u_extract"].value = 0
        for _ in range(2):
            self.fbo_bloom2.use()
            self.bloom_tex1.use(0)
            self.prog_bloom["u_dir"].value = (1.0, 0.0)
            self.vao_bloom.render(moderngl.TRIANGLES)

            self.fbo_bloom1.use()
            self.bloom_tex2.use(0)
            self.prog_bloom["u_dir"].value = (0.0, 1.0)
            self.vao_bloom.render(moderngl.TRIANGLES)

        # ------------------------------------------------------------------
        # 5. CINEMA POST-PROCESS (SSAO + DoF + CA + ACES + Blink + Letterbox)
        # ------------------------------------------------------------------
        self.fbo_out.use()
        self.ctx.viewport = (0, 0, self.width, self.height)
        self.scene_tex.use(0)
        self.bloom_tex1.use(1)
        self.prog_post["u_bloom_str"].value = float(post_cfg.get("bloom", 0.30))
        self.prog_post["u_vignette"].value = float(post_cfg.get("vignette", 0.28))
        self.prog_post["u_contrast"].value = float(post_cfg.get("contrast", 1.10))
        self.prog_post["u_desat"].value = float(post_cfg.get("desat", 0.0))
        self.prog_post["u_flash"].value = float(post_cfg.get("flash", 0.0))
        self.prog_post["u_letterbox"].value = float(post_cfg.get("letterbox", 0.0))
        self.prog_post["u_blink"].value = float(post_cfg.get("blink", 0.0))
        self.prog_post["u_blur"].value = float(post_cfg.get("blur", 0.0))
        self.prog_post["u_ssao"].value = float(post_cfg.get("ssao", 0.72))
        self.prog_post["u_dof_focus"].value = float(post_cfg.get("dof_focus", 8.0))
        self.prog_post["u_dof_str"].value = float(post_cfg.get("dof_str", 0.0))
        self.prog_post["u_time"].value = float(time_s)
        self.vao_post.render(moderngl.TRIANGLES)

        if not read:return
        raw = self.fbo_out.read(components=3, alignment=1)
        arr = np.frombuffer(raw, dtype=np.uint8).reshape((self.height, self.width, 3))
        return np.ascontiguousarray(arr[::-1])

    def _draw_sky(self, style, time_s):
        self.prog_sky["u_sky_top"].value = tuple(style["sky_top"])
        self.prog_sky["u_sky_horizon"].value = tuple(style["sky_horizon"])
        self.prog_sky["u_sun_color"].value = tuple(style["sun_color"])
        self.prog_sky["u_sun_screen"].value = tuple(style.get("sun_screen", (0.7, 0.78)))
        self.prog_sky["u_stars"].value = float(style.get("stars", 0.0))
        self.prog_sky["u_clouds"].value = float(style.get("clouds", 0.85))
        self.prog_sky["u_time"].value = float(time_s)
        self.vao_sky.render(moderngl.TRIANGLES)

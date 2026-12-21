"""Multi-robot story world: Pıtır + a friend Microduck in a three-set scene.

Each robot runs its own copy of the deployed policies on its own observation,
exactly as scripts/infer_policy.py's PolicyInference does for one robot (61D obs:
ang_vel(3) + projected_gravity(3) + joint_pos-HOME(14) + joint_vel(14) +
last_action(14) + command(13)); verified equal to PolicyInference by
story/test_world.py. Actuators are BAM (the model the policies were trained
on), one bam.mujoco.MujocoController per robot.

Deterministic, fixed-step: 50 Hz control, 4 x 5 ms physics.
"""

from __future__ import annotations

import colorsys
import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))
for _s in (sys.stdout, sys.stderr):        # Windows console (cp1254) vs infer_policy's arrows
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import mujoco  # noqa: E402
import onnxruntime as ort  # noqa: E402
import infer_policy as ip  # noqa: E402

STORY_DIR = os.path.join(REPO, "story")
WORLD_XML = os.path.join(STORY_DIR, "scene_world.xml")
ROBOT_DIR = os.path.join(REPO, "src", "mjlab_microduck", "robot", "microduck")
ROBOT_XML = os.path.join(ROBOT_DIR, "robot_allcollisions.xml")   # velstand's training robot
POLICY_DIR = os.path.join(REPO, "policies")

CONTROL_DT, SIM_DT, DECIMATION = 0.02, 0.005, 4
FPS, WIDTH, HEIGHT = 30, 1280, 720
STAND_Z = 0.1157            # settled trunk height under velstand (measured)
HEAD_CAP = np.array([1.10, 1.10, 1.40, 0.31], dtype=np.float32)
GP_PERIOD, GP_END = 4.0, 0.7
FALL_TILT_DEG, FALL_Z = 45.0, 0.045

# ------------------------------------------------------------------ sets
# robot spots (x, y, yaw) per set; friend None = parked off-world
SETS = {
    "S1": {"camera": "cam_S1", "light": "key_S1", "sky": "morning",
           "pitir": (0.0, 0.0, 0.0), "friend": None},
    "S2": {"camera": "cam_S2", "light": "key_S2", "sky": "noon",
           "pitir": (0.0, 10.0, 0.0), "friend": (-0.02, 10.34, -1.0)},
    "S3": {"camera": "cam_S3", "light": "key_S3", "sky": "sunset",
           "pitir": (0.0, -10.0, 0.0), "friend": (0.0, -9.66, -1.0)},
    # v4, story B: forest -> Bulut's house -> campfire
    "S4": {"camera": "cam_S4", "light": "key_S4", "sky": "morning",
           "pitir": (0.0, 30.0, 0.0), "friend": None},
    "S5": {"camera": "cam_S5", "light": "key_S5", "sky": "noon",
           "pitir": (0.0, 40.0, 0.0), "friend": (-0.02, 40.34, -1.0)},
    "S6": {"camera": "cam_S6", "light": "key_S6", "sky": "dusk",
           "pitir": (0.0, 50.0, 0.0), "friend": (0.0, 50.34, -1.0)},
    "close": {"camera": "cam_close", "light": "key_S1", "sky": "morning",
              "pitir": (0.0, 0.0, 0.0), "friend": None},
}
PARK = {"pitir": (30.0, -30.0, 0.0), "friend": (30.0, 30.0, 0.0)}
SKY = {   # (zenith, horizon), haze, headlight ambient
    "morning": ((0.60, 0.78, 0.93), (1.00, 0.94, 0.82), (0.98, 0.93, 0.82), (0.42, 0.40, 0.36)),
    "noon":    ((0.47, 0.70, 0.95), (0.90, 0.95, 0.98), (0.90, 0.94, 0.97), (0.45, 0.45, 0.43)),
    "sunset":  ((0.56, 0.55, 0.80), (1.00, 0.74, 0.50), (1.00, 0.78, 0.58), (0.44, 0.36, 0.32)),
    "dusk":    ((0.20, 0.22, 0.44), (0.86, 0.56, 0.46), (0.62, 0.46, 0.46), (0.34, 0.30, 0.33)),
}
# hanging object on the S2 branch tip (world frame) and where it lands
OBJ_HANG = (-0.24, 10.16, 0.43)
OBJ_GROUND = (0.080, 10.0, 0.018)   # where the ground-pick beak touches (measured)
# ball (v3): visual-only mocap ball. Rest spot = in front of Pıtır's kicking foot,
# the same offset the kick policies were trained with (infer_policy BALL_OFFSET_*).
BALL_R = ip.BALL_RADIUS
BALL_DX, BALL_DY = ip.BALL_OFFSET_X, ip.BALL_OFFSET_ABS_Y
BALL_ROLLIN_S, BALL_ROLLIN_FROM = 1.2, 0.45     # rolls in from this far (m) to the robot's side
BALL_KICK_S, BALL_KICK_D = 1.6, 0.30            # kicked: rolls this far (m) in this time, easing out
BALL_STOP_BEFORE, BALL_PASS_MAX = 0.08, 0.45     # pass to the friend: stops this short of its feet
BALL_KICK_ANGLE = math.radians(75)              # ...angled inward (inside-foot pass: towards the other foot's
                                                # side, in S2 towards the friend) so it stays in shot
KICK_S = 2.0                                     # kick policy runs this long, then back to velstand


JAW_PIVOT = np.array([0.007, 0.0, -0.0145])   # lower-beak side hinge, head-body frame (measured)
FLAMES = ((-0.32, 50.24, 0.05), (-0.30, 50.26, 0.07), (-0.34, 50.22, 0.06))   # = scene_world.xml


class RobotFell(RuntimeError):
    pass


def _tint_friend(spec: mujoco.MjSpec):
    """Orange trim -> teal, yellow soles -> light blue, so the friend reads as another duck."""
    for m in spec.materials:
        r, g, b, a = m.rgba
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        if s > 0.45 and 0.0 <= h <= 0.17:            # orange / yellow parts
            nh = 0.52 if h < 0.09 else 0.56
            m.rgba = [*colorsys.hsv_to_rgb(nh, s * 0.85, v), a]


class Robot:
    """One Microduck: its joints/sensors in the shared model + its policy state."""

    def __init__(self, world: "World", name: str, prefix: str, sessions: dict, ctrl):
        self.w, self.name, self.prefix = world, name, prefix
        m = world.model
        self.sessions = sessions
        self.ctrl = ctrl
        acts = [i for i in range(m.nu)
                if mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i).startswith(prefix)
                and not mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, m.actuator_trnid[i, 0])[len(prefix):].startswith("passive_")]
        self.qidx = np.array([m.jnt_qposadr[m.actuator_trnid[i, 0]] for i in acts])
        self.vidx = np.array([m.jnt_dofadr[m.actuator_trnid[i, 0]] for i in acts])
        sid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SENSOR, prefix + "imu_ang_vel")
        self.gyro_adr = int(m.sensor_adr[sid])
        self.trunk = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, prefix + "trunk_base")
        jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, prefix + "trunk_base_freejoint")
        self.qadr, self.vadr = int(m.jnt_qposadr[jid]), int(m.jnt_dofadr[jid])
        self.mouth = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, prefix + "mouth_tip")
        self.ankle = {f: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, prefix + "ankle_" + f)
                      for f in ("left", "right")}
        self.default = ip.DEFAULT_POSE.copy()
        self.reset_policy()

    # ---------------------------------------------------------- state
    def reset_policy(self):
        self.mode = "walk"           # walk (velstand) | sit (sitstand) | ground_pick
        self.sit_flag = 0.0
        self.gp_phase = 0.0
        self.kick_left_s = 0.0
        self.last_action = np.zeros(14, dtype=np.float32)
        self.twist = np.zeros(3, np.float32)
        self.head = np.zeros(4, np.float32)
        self.body = np.zeros(6, np.float32)

    def place(self, x: float, y: float, yaw: float):
        """Teleport to a standing pose at (x, y, yaw) with zero velocity."""
        d, a = self.w.data, self.qadr
        d.qpos[a:a + 3] = [x, y, STAND_Z]
        d.qpos[a + 3:a + 7] = [math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
        d.qvel[self.vadr:self.vadr + 6] = 0.0
        d.qpos[self.qidx] = self.default
        d.qvel[self.vidx] = 0.0
        self.ctrl.q_target[:] = self.default
        self.ctrl._prev_motor_torque[:] = 0.0
        self.reset_policy()

    # ---------------------------------------------------------- commands
    def set_command(self, twist=(0, 0, 0), head=(0, 0, 0, 0), body=(0,) * 6):
        self.twist = np.asarray(twist, np.float32)
        self.head = np.clip(np.asarray(head, np.float32), -HEAD_CAP, HEAD_CAP)
        self.body = np.asarray(body, np.float32)

    def request(self, mode: str):
        """sit / stand (sitstand policy, posture flag) / walk (velstand) / ground_pick."""
        if mode == "sit":
            self.mode, self.sit_flag = "sit", 1.0
        elif mode == "stand":
            if self.mode == "sit":
                self.sit_flag = 0.0      # same policy stands back up
        elif mode == "walk":
            self.mode = "walk"
        elif mode == "ground_pick" and self.mode != "ground_pick":
            self.mode, self.gp_phase = "ground_pick", 0.0
        elif mode in ("kick_left", "kick_right") and self.mode == "walk":
            self.mode, self.kick_left_s = mode, KICK_S

    def command_vector(self) -> np.ndarray:
        c = np.zeros(13, np.float32)
        if self.mode == "walk":
            c[0:3] = self.twist
            c[3:7], c[7:13] = self.head, self.body
        elif self.mode == "sit":
            c[0] = self.sit_flag             # posture flag; head steerable while seated
            c[3:7], c[7:13] = self.head, self.body
        elif self.mode.startswith("kick"):    # kick policies: trained with an all-zero command
            pass
        else:                                 # ground pick: phase encoding, rest zero
            c[0] = math.cos(2 * math.pi * self.gp_phase)
            c[1] = math.sin(2 * math.pi * self.gp_phase)
        return c

    def observation(self) -> np.ndarray:
        d = self.w.data
        gyro = d.sensordata[self.gyro_adr:self.gyro_adr + 3].astype(np.float32)
        quat = d.xquat[self.trunk].astype(np.float32)
        grav = ip.PolicyInference.quat_rotate_inverse(None, quat, np.array([0, 0, -1], np.float32))
        return np.concatenate([gyro, grav,
                               d.qpos[self.qidx].astype(np.float32) - self.default,
                               d.qvel[self.vidx].astype(np.float32),
                               self.last_action, self.command_vector()]).astype(np.float32)

    def policy_step(self):
        if self.mode == "ground_pick":
            self.gp_phase += CONTROL_DT / GP_PERIOD
            if self.gp_phase >= GP_END:
                self.mode = "walk"           # episode over: back to velstand
        elif self.mode.startswith("kick"):
            self.kick_left_s -= CONTROL_DT
            if self.kick_left_s <= 0:
                self.mode = "walk"
        sess = self.sessions[{"walk": "velstand", "sit": "sitstand", "ground_pick": "ground_pick",
                              "kick_left": "kick_left", "kick_right": "kick_right"}[self.mode]]
        obs = self.observation()[None]
        a = sess.run(None, {sess.get_inputs()[0].name: obs})[0][0].astype(np.float32)
        self.last_action = a.copy()
        self.ctrl.q_target[:] = self.default + a

    # ---------------------------------------------------------- queries
    def pos(self):
        return self.w.data.qpos[self.qadr:self.qadr + 3].copy()

    def yaw(self):
        qw, qx, qy, qz = self.w.data.qpos[self.qadr + 3:self.qadr + 7]
        return math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))

    def tilt_deg(self):
        g = ip.PolicyInference.quat_rotate_inverse(None, self.w.data.xquat[self.trunk].astype(np.float32),
                                                   np.array([0, 0, -1], np.float32))
        return math.degrees(math.acos(float(np.clip(-g[2], -1, 1))))

    def fallen(self):
        return self.tilt_deg() > FALL_TILT_DEG or self.pos()[2] < FALL_Z

    def head_joints(self):
        return self.w.data.qpos[self.qidx[5:9]] - self.default[5:9]

    def mouth_pos(self):
        return self.w.data.site_xpos[self.mouth].copy()

    def foot_pos(self, foot: str):
        return self.w.data.xpos[self.ankle[foot]].copy()


class World:
    def __init__(self, story_object: str = "bell", width=WIDTH, height=HEIGHT, render=True,
                 robots=("pitir", "friend")):
        spec = mujoco.MjSpec.from_file(WORLD_XML)
        for name in robots:
            child = mujoco.MjSpec.from_file(ROBOT_XML)
            for mesh in child.meshes:
                mesh.file = os.path.join(ROBOT_DIR, "assets", mesh.file)
            if name == "friend":
                _tint_friend(child)
            x, y, yaw = PARK[name]
            fr = spec.worldbody.add_frame(pos=[x, y, 0])
            fr.attach_body(child.body("trunk_base"), name + "_", "")

        # BAM: same edit as ip.load_mujoco_with_bam (position -> torque motors)
        bam_model = ip.load_bam_model(ip.BAM_KP_FW, 7.4, 0.0)
        force = bam_model.actuator.vin * bam_model.kt.value / bam_model.R.value
        names = {r: [] for r in robots}
        joints = {j.name: j for j in spec.joints}
        for act in spec.actuators:
            tgt = act.target if isinstance(act.target, str) else act.target.name
            owner = next(r for r in robots if tgt.startswith(r + "_"))
            if tgt[len(owner) + 1:].startswith("passive_"):
                continue
            act.set_to_motor()
            act.forcelimited, act.forcerange, act.ctrllimited = True, (-force, force), False
            act.gear = [1.0, 0, 0, 0, 0, 0]
            names[owner].append(act.name)
            j = joints[tgt]
            j.damping = np.zeros((3, 1))
            j.frictionloss = 0.0
            j.solref_friction = ip.BAM_STIFF_SOLREF_FRICTION
            j.solimp_friction = ip.BAM_STIFF_SOLIMP_FRICTION
        self.model = spec.compile()
        self.model.opt.timestep = SIM_DT
        self.data = mujoco.MjData(self.model)
        from bam.mujoco import MujocoController
        ctrls = {r: MujocoController(bam_model, names[r], self.model, self.data,
                                     vin_drop_gain=0.1, vin_min=ip.BAM_VIN_MIN) for r in robots}
        # compile and the BAM controllers (mj_setConst) recompute <statistic>; the far
        # clouds make the extent ~60 m, and znear/zfar/haze/shadows scale with it
        # (near plane ~0.6 m clipped the robots). Fix it AFTER both.
        self.model.stat.extent = 2.0
        self.model.stat.center[:] = (0, 0, 0.2)
        self._fric0 = self.model.dof_frictionloss.copy()
        self._damp0 = self.model.dof_damping.copy()

        so = ort.SessionOptions()
        so.intra_op_num_threads = 1                       # several renders run in parallel
        sess = {k: ort.InferenceSession(os.path.join(POLICY_DIR, f), so) for k, f in
                (("velstand", "velstand.onnx"), ("sitstand", "alpha_sitstand.onnx"),
                 ("ground_pick", "alpha_ground_pick.onnx"),
                 ("kick_left", "ball_kick_left.onnx"), ("kick_right", "ball_kick_right.onnx"))}
        self.robots = {r: Robot(self, r, r + "_", sess, ctrls[r]) for r in robots}

        m = self.model
        self.mocap = {mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b): int(m.body_mocapid[b])
                      for b in range(m.nbody) if m.body_mocapid[b] >= 0}
        self.cloud0 = {k: self.data.mocap_pos[v].copy() for k, v in self.mocap.items() if k.startswith("cloud")}

        self.story_object = story_object
        self.obj_body = {"bell": "obj_bell", "lantern": "obj_lantern"}.get(story_object)
        self.ball_state, self.ball_t0 = "hidden", 0.0
        self.ball_from = self.ball_rest = (0.0, 0.0)
        self.ball_dir = (1.0, 0.0)
        self.ball_quat = np.array([1.0, 0, 0, 0])
        self.obj_state = "hang"
        self.obj_t0 = 0.0
        self.sky_tex = int(np.where(m.tex_type == mujoco.mjtTexture.mjTEXTURE_SKYBOX)[0][0])
        self._sky_cache = {}
        self.renderer = mujoco.Renderer(m, height, width) if render else None
        self.width, self.height = width, height
        self.t = 0.0
        self.set_name = None
        self.fade = 0.0             # 0 = clear, 1 = black (applied to frames)
        self._init_jaw(robots)
        self.reset("S1")

    def set_plates(self, plates: dict):
        """v4: move the cookie plates (mocap plate_<set>_<robot>) to the given (x, y).
        Used only in the moving video: dancing shifts the robots a few cm, so the plan
        ("plates") puts each plate where that robot really sits down to peck. In the static
        video the plates stay at their scene_world.xml spots in front of the home poses."""
        self._plates = dict(plates)      # reset() re-applies them (mj_resetData clears mocap)
        self._apply_plates()

    def _apply_plates(self):
        for name, (x, y) in getattr(self, "_plates", {}).items():
            mid = self.mocap["plate_" + name]
            self.data.mocap_pos[mid] = (x, y, self.data.mocap_pos[mid][2])

    # ------------------------------------------------------------ beak (v4)
    def _init_jaw(self, robots):
        """The model has no mouth joint: the lower beak (meshes jaw + jaw_soft, on the head
        body <robot>_jaw_soft) is a fixed visual part. To open the beak we rotate those
        visual geoms about the side hinge (JAW_PIVOT, head frame: x up, y side, z back)
        only in the rendered frame: render() writes their world pose into data.geom_xpos/
        geom_xmat after physics, so the model and the simulation are untouched."""
        m = self.model
        self.jaw = {}                    # robot -> opening angle (rad), 0 = closed
        self._jaw_geoms = {}
        for r in robots:
            hb = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, r + "_jaw_soft")
            self._jaw_geoms[r] = (hb, [g for g in range(m.ngeom)
                                       if m.geom_bodyid[g] == hb and m.geom_contype[g] == 0
                                       and m.geom_conaffinity[g] == 0 and m.geom_dataid[g] >= 0
                                       and mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MESH, m.geom_dataid[g])
                                       in (r + "_jaw", r + "_jaw_soft")])
            assert len(self._jaw_geoms[r][1]) == 2, (r, self._jaw_geoms[r])

    def set_jaw(self, robot: str, angle: float):
        self.jaw[robot] = float(angle)

    def _apply_jaw(self):
        m, d = self.model, self.data
        for r, th in self.jaw.items():
            if th <= 1e-4:
                continue
            hb, geoms = self._jaw_geoms[r]
            c, s = math.cos(th), math.sin(th)
            rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
            bR = d.xmat[hb].reshape(3, 3)
            for g in geoms:
                gR = np.zeros(9)
                mujoco.mju_quat2Mat(gR, m.geom_quat[g])
                d.geom_xpos[g] = d.xpos[hb] + bR @ (JAW_PIVOT + rot @ (m.geom_pos[g] - JAW_PIVOT))
                d.geom_xmat[g] = (bR @ rot @ gR.reshape(3, 3)).ravel()

    # ------------------------------------------------------------ setup
    def reset(self, set_name: str = "S1", pitir_pose=None):
        mujoco.mj_resetData(self.model, self.data)
        self._apply_plates()
        self.model.dof_frictionloss[:] = self._fric0      # BAM rewrites these every step
        self.model.dof_damping[:] = self._damp0
        for r in self.robots.values():
            r.ctrl.last_ts = self.data.time
        self.t = 0.0
        self.obj_state, self.obj_t0 = "hang", 0.0
        self.ball_state = "hidden"
        self.goto_set(set_name, pitir_pose=pitir_pose)

    def goto_set(self, set_name: str, pitir_pose=None):
        """Cut to a set: place robots on their spots (friend parked if absent), switch
        camera, key light and sky. Called while the frame is faded to black."""
        s = SETS[set_name]
        for name, r in self.robots.items():
            pose = s.get(name) or PARK[name]
            if name == "pitir" and pitir_pose is not None:
                pose = pitir_pose
            r.place(*pose)
        mujoco.mj_forward(self.model, self.data)
        m = self.model
        for i in range(m.nlight):
            n = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_LIGHT, i)
            if n.startswith("key_"):
                m.light_active[i] = int(n == s["light"] or n.startswith(s["light"] + "_"))
        self.set_sky(s["sky"])
        self.ball_state = "hidden"           # a ball never crosses a cut (plan places it again)
        self.set_name = set_name
        self.camera = s["camera"]

    def set_sky(self, name: str):
        top, horizon, haze, amb = SKY[name]
        m = self.model
        m.vis.rgba.haze[:3] = haze
        m.vis.headlight.ambient[:] = amb
        if name not in self._sky_cache:
            w, h = int(m.tex_width[self.sky_tex]), int(m.tex_height[self.sky_tex])
            tmp = mujoco.MjModel.from_xml_string(
                f'<mujoco><asset><texture type="skybox" builtin="gradient" rgb1="{top[0]} {top[1]} {top[2]}" '
                f'rgb2="{horizon[0]} {horizon[1]} {horizon[2]}" width="{w}" height="{h}"/></asset></mujoco>')
            self._sky_cache[name] = tmp.tex_data.copy()
        adr = int(m.tex_adr[self.sky_tex])
        data = self._sky_cache[name]
        m.tex_data[adr:adr + data.size] = data
        if self.renderer is not None:
            mujoco.mjr_uploadTexture(m, self.renderer._mjr_context, self.sky_tex)

    # ------------------------------------------------------------ story object
    def object_event(self, what: str):
        """'fall' (drops from the branch to the grass) | 'hang' | 'hidden'."""
        self.obj_state, self.obj_t0 = what, self.t

    def obj_ground_pos(self):
        return OBJ_GROUND

    # ------------------------------------------------------------ ball
    def ball_event(self, what: str, foot: str = "right"):
        if what in ("rest", "rollin"):
            self.ball_foot = foot
        """'rest' (appears in front of Pıtır's foot) | 'rollin' (rolls in from the side to
        that spot) | 'kicked' (rolls away along Pıtır's heading) | 'hidden'."""
        if what in ("rest", "rollin"):
            # in front of Pıtır's ACTUAL foot: gestures leave a few cm / degrees of drift,
            # and the kick only reaches a ball where the policy was trained to find it.
            # (static: Pıtır stands on its spot, so both conditions match to ~1 cm.)
            r = self.robots["pitir"]
            p = r.pos()
            x, y, yaw = float(p[0]), float(p[1]), r.yaw()
            dy = -BALL_DY if foot == "right" else BALL_DY
            rest = (x + math.cos(yaw) * BALL_DX - math.sin(yaw) * dy,
                    y + math.sin(yaw) * BALL_DX + math.cos(yaw) * dy)
            side = -1.0 if foot == "right" else 1.0          # comes in from the kicking foot's side
            self.ball_rest = rest
            self.ball_from = (rest[0] - math.sin(yaw) * side * BALL_ROLLIN_FROM,
                              rest[1] + math.cos(yaw) * side * BALL_ROLLIN_FROM)
        if what == "kicked":
            self.ball_from = self.ball_pos2()
            self.ball_dist = BALL_KICK_D
            fr = self.robots.get("friend")
            if fr is not None and SETS[self.set_name].get("friend") is not None:
                # a pass: straight to the friend's feet (in shot, and what the story says)
                fp = fr.pos()
                dx, dy = fp[0] - self.ball_from[0], fp[1] - self.ball_from[1]
                d = math.hypot(dx, dy)
                self.ball_dir = (dx / d, dy / d)
                self.ball_dist = max(0.10, min(d - BALL_STOP_BEFORE, BALL_PASS_MAX))
            else:
                side = 1.0 if getattr(self, "ball_foot", "right") == "right" else -1.0   # + = robot's left
                yaw = self.robots["pitir"].yaw() + side * BALL_KICK_ANGLE
                self.ball_dir = (math.cos(yaw), math.sin(yaw))
        self.ball_state, self.ball_t0 = what, self.t

    def ball_pos2(self):
        return tuple(self.data.mocap_pos[self.mocap["obj_ball"]][:2])

    def _roll(self, p_prev, p_new):
        """Rotate the ball as if it rolled from p_prev to p_new (no slipping)."""
        dx, dy = p_new[0] - p_prev[0], p_new[1] - p_prev[1]
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            return
        ang = dist / BALL_R
        ax = np.array([-dy, dx, 0.0]) / dist                 # rolling axis (horizontal, perpendicular)
        q = np.array([math.cos(ang / 2), *(math.sin(ang / 2) * ax)])
        mujoco.mju_mulQuat(self.ball_quat, q, self.ball_quat.copy())

    def _update_ball(self):
        d = self.data
        mid = self.mocap["obj_ball"]
        prev = tuple(d.mocap_pos[mid][:2])
        st, tau = self.ball_state, self.t - self.ball_t0
        if st == "hidden":
            d.mocap_pos[mid] = (0, 0, -5)
            return
        if st == "rest":
            p = self.ball_rest
        elif st == "rollin":
            u = min(tau / BALL_ROLLIN_S, 1.0)
            u = 1 - (1 - u) ** 2                                 # eases out (slows down)
            p = (self.ball_from[0] + (self.ball_rest[0] - self.ball_from[0]) * u,
                 self.ball_from[1] + (self.ball_rest[1] - self.ball_from[1]) * u)
            if tau >= BALL_ROLLIN_S:
                self.ball_state = "rest"
        else:                                                    # kicked
            u = min(tau / BALL_KICK_S, 1.0)
            s = getattr(self, "ball_dist", BALL_KICK_D) * (1 - (1 - u) ** 2)
            p = (self.ball_from[0] + self.ball_dir[0] * s, self.ball_from[1] + self.ball_dir[1] * s)
        if prev[0] > -100 and d.mocap_pos[mid][2] > 0:
            self._roll(prev, p)
        d.mocap_pos[mid] = (p[0], p[1], BALL_R)
        d.mocap_quat[mid] = self.ball_quat

    def _update_object(self):
        d = self.data
        self._update_ball()
        for b in ("obj_bell", "obj_lantern"):
            if b != self.obj_body:
                d.mocap_pos[self.mocap[b]] = (0, 0, -5)
        if self.obj_body is None:
            return
        mid = self.mocap[self.obj_body]
        if self.obj_state == "hang":
            sway = 0.006 * math.sin(1.3 * self.t)
            d.mocap_pos[mid] = (OBJ_HANG[0] + sway, OBJ_HANG[1], OBJ_HANG[2])
        elif self.obj_state == "fall":
            tau = min((self.t - self.obj_t0) / 0.55, 1.0)       # ~0.55 s drop, eased
            z = OBJ_HANG[2] + (OBJ_GROUND[2] - OBJ_HANG[2]) * tau * tau
            x = OBJ_HANG[0] + (OBJ_GROUND[0] - OBJ_HANG[0]) * tau
            y = OBJ_HANG[1] + (OBJ_GROUND[1] - OBJ_HANG[1]) * tau
            d.mocap_pos[mid] = (x, y, z)
            if tau >= 1.0:
                self.obj_state = "ground"
        elif self.obj_state == "ground":
            d.mocap_pos[mid] = OBJ_GROUND
        elif self.obj_state == "beak":        # held at Pıtır's beak (moving condition)
            p = self.robots["pitir"].mouth_pos()
            d.mocap_pos[mid] = (p[0], p[1], p[2] - 0.035)
        else:
            d.mocap_pos[mid] = (0, 0, -5)

    def _update_decor(self):
        d = self.data
        for k, p0 in self.cloud0.items():           # drift ~0.25 m/s, wrap around
            y = (p0[1] + 0.25 * self.t + 40) % 80 - 40
            d.mocap_pos[self.mocap[k]] = (p0[0], y, p0[2])
        a = 0.6 * self.t                             # mill blades
        d.mocap_quat[self.mocap["mill_hub"]] = (math.cos(a / 2), math.sin(a / 2), 0, 0)
        # campfire flames: deterministic flicker (height bob + sway), stars only at dusk
        for k, (x0, y0, z0) in enumerate(FLAMES):
            t = self.t
            dz = 0.010 * math.sin(11.0 * t + 1.7 * k) + 0.006 * math.sin(17.3 * t + 0.9 * k)
            dx = 0.004 * math.sin(7.1 * t + 2.3 * k)
            d.mocap_pos[self.mocap[f"flame{k}"]] = (x0 + dx, y0, z0 + dz)
        d.mocap_pos[self.mocap["stars"]] = (0, 50, 0) if self.set_name == "S6" else (0, 0, -50)
        self._update_object()

    # ------------------------------------------------------------ stepping
    def control_step(self):
        for r in self.robots.values():
            r.policy_step()
        self._update_decor()
        for _ in range(DECIMATION):
            for r in self.robots.values():
                r.ctrl.update()
            mujoco.mj_step(self.model, self.data)
        self.t += CONTROL_DT
        if not np.all(np.isfinite(self.data.qpos)):
            raise RobotFell("simulation produced NaN")

    def render(self, camera: str | None = None) -> np.ndarray:
        self._apply_jaw()        # frame only; the next physics step recomputes geom poses
        self.renderer.update_scene(self.data, camera=camera or self.camera)
        img = self.renderer.render()
        if self.fade > 0:
            img = (img.astype(np.float32) * (1.0 - self.fade)).astype(np.uint8)
        return img


def wrap_angle(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi

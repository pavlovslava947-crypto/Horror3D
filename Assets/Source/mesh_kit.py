"""Low-poly, single-material mesh builder used by build_models.py (runs inside Blender)."""
from __future__ import annotations

import math
from dataclasses import dataclass

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def V(*args):
    if len(args) == 1:
        return Vector(args[0])
    return Vector(args)


def rot_matrix(rot=None, center=(0, 0, 0)):
    m = Matrix.Translation(Vector(center))
    if rot is not None:
        if isinstance(rot, Matrix):
            r = rot.to_4x4()
        else:
            r = Euler(tuple(rot), "XYZ").to_matrix().to_4x4()
        m = m @ r
    return m


class MeshBuilder:
    def __init__(self, asset: str, meta: dict):
        self.asset = asset
        self.meta = meta[asset]["regions"]
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.face_uvs: list[list[tuple[float, float]]] = []
        self.face_smooth: list[bool] = []
        self._tmp_matrix = Matrix.Identity(4)

    # ---------------- UV + raw geometry helpers ----------------
    def region(self, name: str):
        if name not in self.meta:
            raise KeyError(f"{self.asset}: unknown texture region {name!r}; available: {sorted(self.meta)}")
        return self.meta[name]["uv"]

    def uv(self, name: str, u: float, v: float, *, tile_u: float = 1.0, tile_v: float = 1.0, repeat: bool = False):
        u0, v0, u1, v1 = self.region(name)
        if repeat:
            u = u % 1.0
            v = v % 1.0
        return (u0 + (u1 - u0) * (u * tile_u), v0 + (v1 - v0) * (v * tile_v))

    def _add_verts(self, pts):
        base = len(self.verts)
        for p in pts:
            p = Vector(p)
            if self._tmp_matrix is not None:
                p = self._tmp_matrix @ p
            self.verts.append((float(p.x), float(p.y), float(p.z)))
        return list(range(base, len(self.verts)))

    def _face(self, indices, uvs, smooth=False):
        if len(indices) != len(uvs):
            raise ValueError("uv count mismatch")
        self.faces.append(tuple(indices))
        self.face_uvs.append([(float(u), float(v)) for u, v in uvs])
        self.face_smooth.append(bool(smooth))

    # ---------------- primitives ----------------
    def quad(self, points, region, *, uvs=None, smooth=False, normal=None):
        pts = [Vector(p) for p in points]
        if normal is not None:
            n = (pts[1] - pts[0]).cross(pts[2] - pts[1])
            if n.dot(Vector(normal)) < 0:
                pts.reverse()
                if uvs is not None:
                    uvs = list(reversed(uvs))
        if uvs is None:
            uvs = [self.uv(region, 0, 0), self.uv(region, 1, 0), self.uv(region, 1, 1), self.uv(region, 0, 1)]
        else:
            # uvs may be given in target (non-reversed) order. If the points were
            # flipped above, remap the coordinates according to the original corner order.
            if normal is not None:
                n = (Vector(points[1]) - Vector(points[0])).cross(Vector(points[2]) - Vector(points[1]))
                if n.dot(Vector(normal)) < 0:
                    uvs = list(reversed(uvs))
            uvs = [tuple(uv) for uv in uvs]
        idx = self._add_verts(pts)
        self._face(idx, uvs, smooth)

    def tri(self, points, region, *, uvs=None, smooth=False, normal=None):
        pts = [Vector(p) for p in points]
        if uvs is None:
            uvs = [self.uv(region, 0, 0), self.uv(region, 1, 0), self.uv(region, 0.5, 1)]
        if normal is not None:
            n = (pts[1] - pts[0]).cross(pts[2] - pts[1])
            if n.dot(Vector(normal)) < 0:
                pts.reverse()
                uvs = list(reversed(uvs))
        idx = self._add_verts(pts)
        self._face(idx, [tuple(uv) for uv in uvs], smooth)

    def grid(self, rows, region, *, closed_u=False, closed_v=False, smooth=True, normal=None,
             uvs=None, flip=False):
        """Quad grid from a list of rows (each row is a list of points).

        row index increases with V; column index increases with U.  Use `flip` or
        `normal` when the natural winding does not match the intended outward side.
        """
        nr, nc = len(rows), len(rows[0])
        if normal is not None:
            a, b, c = Vector(rows[0][0]), Vector(rows[0][1]), Vector(rows[1][1])
            if (b - a).cross(c - b).dot(Vector(normal)) < 0:
                flip = not flip
        flat = [Vector(p) for row in rows for p in row]
        base = len(self.verts)
        mat = self._tmp_matrix
        for p in flat:
            p = mat @ p
            self.verts.append((float(p.x), float(p.y), float(p.z)))
        for j in range(nr - 1 + (1 if closed_v else 0)):
            j1 = (j + 1) % nr
            for i in range(nc - 1 + (1 if closed_u else 0)):
                i1 = (i + 1) % nc
                ids = [base + j * nc + i, base + j * nc + i1, base + j1 * nc + i1, base + j1 * nc + i]
                if uvs is None:
                    cu0, cu1 = i / (nc - 1 if not closed_u else nc), (i + 1) / (nc - 1 if not closed_u else nc)
                    cv0, cv1 = j / (nr - 1 if not closed_v else nr), (j + 1) / (nr - 1 if not closed_v else nr)
                    fu = uv_generic = None
                    cuv = [self.uv(region, cu0, cv0), self.uv(region, cu1, cv0),
                           self.uv(region, cu1, cv1), self.uv(region, cu0, cv1)]
                else:
                    cuv = [uvs[j][i], uvs[j][i1], uvs[j1][i1], uvs[j1][i]]
                if flip:
                    ids = [ids[0], ids[3], ids[2], ids[1]]
                    cuv = [cuv[0], cuv[3], cuv[2], cuv[1]]
                self._face(ids, cuv, smooth)

    def box(self, center, size, region, *, faces=None, skip=(), rot=None, smooth=False):
        """Axis-aligned or rotated box.

        `faces` maps side names ('front','back','left','right','top','bottom') to
        texture regions.  Front is -Y.
        """
        faces = faces or {}
        sx, sy, sz = (float(size[0]) / 2, float(size[1]) / 2, float(size[2]) / 2)
        mat = rot_matrix(rot, center)
        old = self._tmp_matrix
        self._tmp_matrix = old @ mat
        loc = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
               (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        ids = self._add_verts(loc)
        side_defs = {
            "front": [0, 1, 5, 4],
            "back": [2, 3, 7, 6],
            "right": [1, 2, 6, 5],
            "left": [3, 0, 4, 7],
            "top": [4, 5, 6, 7],
            "bottom": [3, 2, 1, 0],
        }
        for name, inds in side_defs.items():
            if name in skip:
                continue
            rn = faces.get(name, region)
            uvs = [self.uv(rn, 0, 0), self.uv(rn, 1, 0), self.uv(rn, 1, 1), self.uv(rn, 0, 1)]
            self._face([ids[i] for i in inds], uvs, smooth)
        self._tmp_matrix = old

    def beam(self, p0, p1, width, depth, region, *, up_ref=(0, 1, 0), faces=None, smooth=False):
        """A rectangular beam from p0 to p1 (width and depth across the section)."""
        p0, p1 = Vector(p0), Vector(p1)
        t = (p1 - p0)
        L = t.length
        if L < 1e-7:
            return
        t.normalize()
        ref = Vector(up_ref)
        if abs(t.dot(ref)) > 0.97:
            ref = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        side = t.cross(ref)
        if side.length < 1e-6:
            side = t.cross(Vector((1, 0, 0)))
        side.normalize()
        up = side.cross(t)
        if up.length < 1e-6:
            up = Vector((0, 0, 1))
        up.normalize()
        m = Matrix.Identity(4)
        for r in range(3):
            m[r][0] = side[r]
            m[r][1] = up[r]
            m[r][2] = t[r]
            m[r][3] = (p0[r] + p1[r]) * 0.5
        old = self._tmp_matrix
        self._tmp_matrix = old @ m
        self.box((0, 0, 0), (width, depth, L), region, faces=faces, smooth=smooth)
        self._tmp_matrix = old

    def cylinder(self, p0, p1, r0, r1, sides, side_region, *, cap_start=None, cap_end=None,
                 smooth=False, angle_offset=0.0, side_uv=True, caps=True, cap_uv_scale=1.0):
        p0, p1 = Vector(p0), Vector(p1)
        t = p1 - p0
        if t.length < 1e-7:
            return
        t.normalize()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((0, 1, 0))
        U = ref.cross(t)
        if U.length < 1e-6:
            U = Vector((1, 0, 0))
        U.normalize()
        Vv = t.cross(U)
        Vv.normalize()
        base = len(self.verts)
        ring0, ring1 = [], []
        for i in range(sides):
            ang = 2 * math.pi * i / sides + angle_offset
            radial = math.cos(ang) * U + math.sin(ang) * Vv
            q0 = p0 + radial * r0
            q0 = self._tmp_matrix @ q0
            self.verts.append(tuple(q0))
            ring0.append(len(self.verts) - 1)
        for i in range(sides):
            ang = 2 * math.pi * i / sides + angle_offset
            radial = math.cos(ang) * U + math.sin(ang) * Vv
            q1 = self._tmp_matrix @ (p1 + radial * r1)
            self.verts.append(tuple(q1))
            ring1.append(len(self.verts) - 1)
        for i in range(sides):
            i1 = (i + 1) % sides
            u0, u1 = i / sides, (i + 1) / sides
            cuv = [self.uv(side_region, u0, 0), self.uv(side_region, u1, 0),
                   self.uv(side_region, u1, 1), self.uv(side_region, u0, 1)]
            self._face([ring0[i], ring0[i1], ring1[i1], ring1[i]], cuv, smooth)
        if caps:
            if cap_start is not None:
                rs = cap_start
                ring = ring0
                # start cap faces -t. A forward ring has +t normal, so reverse it.
                for i in range(sides):
                    i1 = (i + 1) % sides
                    a0, a1 = 2 * math.pi * i / sides + angle_offset, 2 * math.pi * i1 / sides + angle_offset
                    c = self.uv(rs, 0.5, 0.5)
                    uv0 = self.uv(rs, 0.5 + 0.5 * cap_uv_scale * math.cos(a0), 0.5 + 0.5 * cap_uv_scale * math.sin(a0))
                    uv1 = self.uv(rs, 0.5 + 0.5 * cap_uv_scale * math.cos(a1), 0.5 + 0.5 * cap_uv_scale * math.sin(a1))
                    self._face([ring[i], ring[i1], base + sides * 2], [c, uv1, uv0], False) if False else None
                # simpler robust fan: add a dedicated centre vertex, use order that faces -t
                cc = self._tmp_matrix @ p0
                ci = base + 0
                # use one of the existing vertices as centre? no — append a centre vertex
                # (the ring indices stay valid; appended centre is after both rings)
                self.verts.append(tuple(cc))
                cidx = len(self.verts) - 1
                c_uv = self.uv(rs, 0.5, 0.5)
                for i in range(sides):
                    i1 = (i + 1) % sides
                    a0, a1 = 2 * math.pi * i / sides + angle_offset, 2 * math.pi * i1 / sides + angle_offset
                    uv0 = self.uv(rs, 0.5 + 0.5 * cap_uv_scale * math.cos(a0), 0.5 + 0.5 * cap_uv_scale * math.sin(a0))
                    uv1 = self.uv(rs, 0.5 + 0.5 * cap_uv_scale * math.cos(a1), 0.5 + 0.5 * cap_uv_scale * math.sin(a1))
                    self._face([cidx, ring[i1], ring[i]], [c_uv, uv1, uv0], False)
            if cap_end is not None:
                rs = cap_end
                cc = self._tmp_matrix @ p1
                self.verts.append(tuple(cc))
                cidx = len(self.verts) - 1
                c_uv = self.uv(rs, 0.5, 0.5)
                for i in range(sides):
                    i1 = (i + 1) % sides
                    a0, a1 = 2 * math.pi * i / sides + angle_offset, 2 * math.pi * i1 / sides + angle_offset
                    uv0 = self.uv(rs, 0.5 + 0.5 * cap_uv_scale * math.cos(a0), 0.5 + 0.5 * cap_uv_scale * math.sin(a0))
                    uv1 = self.uv(rs, 0.5 + 0.5 * cap_uv_scale * math.cos(a1), 0.5 + 0.5 * cap_uv_scale * math.sin(a1))
                    self._face([cidx, ring1[i], ring1[i1]], [c_uv, uv0, uv1], False)

    def tube(self, points, radius, sides, region, *, radii=None, caps=True, smooth=True, closed=False):
        """Sweep a circular tube through a polyline (rotation-minimising frames)."""
        pts = [Vector(p) for p in points]
        n = len(pts)
        if n < 2:
            return
        radii = radii or [radius] * n
        tangents = []
        for i in range(n):
            if closed:
                t = (pts[(i + 1) % n] - pts[(i - 1) % n])
            elif i == 0:
                t = pts[1] - pts[0]
            elif i == n - 1:
                t = pts[-1] - pts[-2]
            else:
                t = (pts[i + 1] - pts[i - 1])
            if t.length < 1e-8:
                t = Vector((1, 0, 0))
            tangents.append(t.normalized())
        # initial frame
        t0 = tangents[0]
        ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((0, 1, 0))
        U = ref.cross(t0).normalized()
        frames = []
        for i in range(n):
            t = tangents[i]
            U = (U - t * U.dot(t))
            if U.length < 1e-6:
                ref = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
                U = ref.cross(t)
            U.normalize()
            Vv = t.cross(U).normalized()
            frames.append((U.copy(), Vv.copy(), t.copy()))
        base = len(self.verts)
        for i in range(n):
            U, Vv, _t = frames[i]
            for j in range(sides):
                ang = 2 * math.pi * j / sides
                p = pts[i] + radii[i] * (math.cos(ang) * U + math.sin(ang) * Vv)
                p = self._tmp_matrix @ p
                self.verts.append(tuple(p))
        nseg = n if closed else n - 1
        for i in range(nseg):
            i1 = (i + 1) % n
            for j in range(sides):
                j1 = (j + 1) % sides
                ids = [base + i * sides + j, base + i * sides + j1, base + i1 * sides + j1, base + i1 * sides + j]
                u0, u1 = j / sides, (j + 1) / sides
                v0, v1 = i / nseg, (i + 1) / nseg
                cuv = [self.uv(region, u0, v0), self.uv(region, u1, v0), self.uv(region, u1, v1), self.uv(region, u0, v1)]
                self._face(ids, cuv, smooth)
        if caps and not closed:
            for end in (0, n - 1):
                U, Vv, t = frames[end]
                centre = self._tmp_matrix @ pts[end]
                self.verts.append(tuple(centre))
                cidx = len(self.verts) - 1
                c_uv = self.uv(region, 0.5, 0.5)
                for j in range(sides):
                    j1 = (j + 1) % sides
                    a0, a1 = 2 * math.pi * j / sides, 2 * math.pi * j1 / sides
                    def cu(a):
                        return self.uv(region, 0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a))
                    if end == 0:
                        self._face([cidx, base + j1, base + j], [c_uv, cu(a1), cu(a0)], False)
                    else:
                        b = base + (n - 1) * sides
                        self._face([cidx, b + j, b + j1], [c_uv, cu(a0), cu(a1)], False)

    def superellipsoid(self, center, size, top_region, side_region, *, seg_u=12, seg_v=5, exponent=0.6,
                       rot=None, smooth=True, bottom_region=None):
        cx = Vector(center)
        sx, sy, sz = (float(size[0]) / 2, float(size[1]) / 2, float(size[2]) / 2)
        e = exponent
        def sgnpow(v, p):
            return math.copysign(abs(v) ** p, v)
        mat = rot_matrix(rot, (0, 0, 0))
        rings = []
        nlat = max(2, seg_v)
        for j in range(nlat):
            theta = -math.pi / 2 + (j + 1) * math.pi / (nlat + 1)
            ct, st = math.cos(theta), math.sin(theta)
            ring = []
            for i in range(seg_u):
                phi = 2 * math.pi * i / seg_u
                x = sx * sgnpow(ct, e) * sgnpow(math.cos(phi), e)
                y = sy * sgnpow(ct, e) * sgnpow(math.sin(phi), e)
                z = sz * sgnpow(st, e)
                p = mat @ Vector((x, y, z)) + cx
                ring.append(p)
            rings.append(ring)
        bottom_pole = mat @ Vector((0, 0, -sz)) + cx
        top_pole = mat @ Vector((0, 0, sz)) + cx
        base = len(self.verts)
        for ring in rings:
            for p in ring:
                self.verts.append(tuple(p))
        def planar_uv(region, local_xy, local_z):
            # planar XY mapping for top-ish skin
            x, y, _ = local_xy
            return self.uv(region, 0.5 + 0.5 * x / sx, 0.5 + 0.5 * y / sy)
        # side quads
        for j in range(nlat - 1):
            theta_mid = -math.pi / 2 + (j + 1.5) * math.pi / (nlat + 1)
            use_top = (theta_mid > 0.08)
            for i in range(seg_u):
                i1 = (i + 1) % seg_u
                ids = [base + j * seg_u + i, base + j * seg_u + i1,
                       base + (j + 1) * seg_u + i1, base + (j + 1) * seg_u + i]
                if use_top:
                    rn = top_region
                    pts_local = []
                    for jj, ii in ((j, i), (j, i1), (j + 1, i1), (j + 1, i)):
                        # recover local coordinates in the unrotated superellipsoid for planar UV
                        pp = rings[jj][ii] - cx
                        if rot is not None:
                            pp = mat.inverted() @ pp
                        pts_local.append(pp)
                    uvs = [planar_uv(rn, (p.x, p.y, 0), p.z) for p in pts_local]
                else:
                    rn = bottom_region or side_region
                    u0, u1 = i / seg_u, (i + 1) / seg_u
                    v0, v1 = (j + 1) / (nlat + 1), (j + 2) / (nlat + 1)
                    uvs = [self.uv(rn, u0, v0), self.uv(rn, u1, v0), self.uv(rn, u1, v1), self.uv(rn, u0, v1)]
                self._face(ids, uvs, smooth)
        # poles
        self.verts.append(tuple(bottom_pole)); bot = len(self.verts) - 1
        self.verts.append(tuple(top_pole)); top = len(self.verts) - 1
        bot_uv = self.uv(bottom_region or side_region, 0.5, 0.5)
        top_uv = self.uv(top_region, 0.5, 0.5)
        for i in range(seg_u):
            i1 = (i + 1) % seg_u
            # bottom fan faces downward
            self._face([bot, base + i1, base + i], [bot_uv, bot_uv, bot_uv], smooth)
            b = base + (nlat - 1) * seg_u
            self._face([top, b + i, b + i1], [top_uv, top_uv, top_uv], smooth)

    def beveled_box(self, center, size, bevel, region, *, top_region=None, side_region=None,
                    bottom_region=None, rot=None, smooth=False, segments=1):
        """Rounded/chamfered box created with bmesh bevel; UVs assigned by dominant normal."""
        sx, sy, sz = float(size[0]), float(size[1]), float(size[2])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= sx
            v.co.y *= sy
            v.co.z *= sz
        b = min(float(bevel), min(sx, sy, sz) * 0.48)
        if b > 1e-5:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, offset_type="OFFSET", segments=segments,
                            profile=0.5, affect="EDGES", clamp_overlap=True)
        bm.verts.index_update()
        bm.faces.index_update()
        bm.normal_update()
        mat = rot_matrix(rot, center)
        vmap = {}
        base = len(self.verts)
        for v in bm.verts:
            vmap[v.index] = len(self.verts)
            p = mat @ v.co
            self.verts.append((p.x, p.y, p.z))
        for f in bm.faces:
            n = f.normal.copy()
            if rot is not None:
                n = mat.to_3x3() @ n
            rn = region
            if n.z > 0.5:
                rn = top_region or region
            elif n.z < -0.5:
                rn = bottom_region or region
            elif abs(n.z) <= 0.5:
                rn = side_region or region
            ids = [vmap[v.index] for v in f.verts]
            uvs = []
            for v in f.verts:
                x, y, z = v.co
                if rn in (top_region, bottom_region) and top_region is not None and n.z > 0.5 or (bottom_region is not None and n.z < -0.5):
                    u, vv = 0.5 + x / sx, 0.5 + y / sy
                elif top_region is not None and bottom_region is None and n.z < -0.5:
                    u, vv = 0.5 + x / sx, 0.5 + y / sy
                elif abs(n.y) >= abs(n.x):
                    u, vv = 0.5 + x / sx, 0.5 + z / sz
                else:
                    u, vv = 0.5 + y / sy, 0.5 + z / sz
                uvs.append(self.uv(rn, min(0.999, max(0.001, u)), min(0.999, max(0.001, vv))))
            self._face(ids, uvs, smooth)
        bm.free()

    # ---------------- final Blender mesh ----------------
    def to_object(self, name, material, collection=None):
        mesh = bpy.data.meshes.new(name + "_mesh")
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update(calc_edges=True)
        if len(mesh.polygons) != len(self.faces):
            raise RuntimeError(f"face count mismatch: {len(mesh.polygons)} vs {len(self.faces)}")
        uv_layer = mesh.uv_layers.new(name="UVMap")
        # from_pydata preserves face order; loop order matches input corner order.
        loop_uvs = [uv for face in self.face_uvs for uv in face]
        for li, uv in enumerate(loop_uvs):
            uv_layer.data[li].uv = uv
        for poly, sm in zip(mesh.polygons, self.face_smooth):
            poly.use_smooth = sm
        mesh.materials.append(material)
        obj = bpy.data.objects.new(name, mesh)
        (collection or bpy.context.scene.collection).objects.link(obj)
        # validate and orient closed islands outward
        mesh.validate(verbose=False, clean_customdata=False)
        _orient_closed_islands(mesh)
        mesh.update()
        return obj


def _orient_closed_islands(mesh):
    """Recalculate normals only for closed, manifold islands (boxes, tubes, cushions)."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()
    seen = set()
    for f in bm.faces:
        if f.index in seen:
            continue
        stack = [f]
        comp = []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        # closed if every edge in the island has exactly two incident faces
        edges = {e for ff in comp for e in ff.edges}
        if not all(len(e.link_faces) == 2 for e in edges):
            continue
        bmesh.ops.recalc_face_normals(bm, faces=comp)
        vol = 0.0
        for ff in comp:
            vs = [v.co for v in ff.verts]
            for k in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=comp)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()


def make_material(name: str, image_path: str):
    img = bpy.data.images.load(str(image_path), check_existing=False)
    img.name = name + "_albedo"
    img.colorspace_settings.name = "sRGB"
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.diffuse_color = (0.65, 0.68, 0.65, 1.0)
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.name = "PS1_Atlas"
    tex.label = "PS1 Albedo (Closest / Point filtering)"
    tex.image = img
    tex.interpolation = "Closest"
    tex.extension = "CLIP"
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.16
    elif "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = 0.16
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.0
    mat.use_backface_culling = True
    return mat

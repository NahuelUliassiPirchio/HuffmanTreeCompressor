"""
Huffman Tree Construction — Manim animation
Usage:
    cd <project-root>
    ./build/huffman --export steps.json <input-file>
    manim -pql animation/huffman.py HuffmanAnimation      # low quality preview
    manim -pqh animation/huffman.py HuffmanAnimation      # high quality

Tip: use a short input (~10-20 unique chars) for a readable tree.
Example:
    echo "abracadabra" > demo.txt
    ./build/huffman --export steps.json demo.txt
"""
from manim import *
import json, os

JSON_PATH = os.getenv("HUFFMAN_JSON", "steps.json")

C_LEAF      = ManimColor("#4CAF50")
C_INTERNAL  = ManimColor("#2196F3")
C_HIGHLIGHT = ManimColor("#FFC107")
C_EDGE      = ManimColor("#607D8B")
C_CODE      = ManimColor("#FF9800")


def char_label(charCode, char):
    if charCode == 10:  return "\\n"
    if charCode == 32:  return "SP"
    if charCode == 9:   return "\\t"
    return char if char else f"#{charCode}"


class HuffmanAnimation(MovingCameraScene):

    # ── data loading ──────────────────────────────────────────────────────────

    def load(self):
        with open(JSON_PATH) as f:
            steps = json.load(f)["steps"]
        freq_step   = next(s for s in steps if s["type"] == "frequency_table")
        merge_steps = [s for s in steps if s["type"] == "merge"]
        code_step   = next(s for s in steps if s["type"] == "code_table")
        return freq_step, merge_steps, code_step

    def build_nodes(self, freq_step, merge_steps, code_step):
        nodes = {}

        for leaf in freq_step["leaves"]:
            cid = leaf["charCode"]
            nodes[cid] = dict(
                id=cid,
                label=char_label(cid, leaf.get("char", "")),
                freq=leaf["freq"],
                isLeaf=True,
                left=None, right=None,
                code="",
            )

        for m in merge_steps:
            pid = m["parent"]["id"]
            nodes[pid] = dict(
                id=pid, label="",
                freq=m["parent"]["freq"],
                isLeaf=False,
                left=m["left"]["id"],
                right=m["right"]["id"],
                code="",
            )

        for entry in code_step["entries"]:
            nodes[entry["charCode"]]["code"] = entry["code"]

        root_id = merge_steps[-1]["parent"]["id"]
        return nodes, root_id

    # ── layout ────────────────────────────────────────────────────────────────

    def compute_layout(self, root_id, nodes, h_step=1.3, v_step=1.1):
        counter = [0]

        def place(nid, depth):
            n = nodes[nid]
            if n["left"] is None:
                n["col"] = float(counter[0])
                counter[0] += 1
            else:
                place(n["left"], depth + 1)
                place(n["right"], depth + 1)
                n["col"] = (nodes[n["left"]]["col"] + nodes[n["right"]]["col"]) / 2
            n["depth"] = depth

        place(root_id, 0)

        num_leaves = counter[0]
        max_depth  = max(n["depth"] for n in nodes.values())
        x_offset   = (num_leaves - 1) / 2 * h_step

        for n in nodes.values():
            n["pos"] = np.array([
                n["col"] * h_step - x_offset,
                -n["depth"] * v_step,
                0,
            ])

        return num_leaves, max_depth

    # ── mobjects ─────────────────────────────────────────────────────────────

    def make_mob(self, node):
        if node["isLeaf"]:
            circle = Circle(
                radius=0.38, color=C_LEAF,
                fill_color=C_LEAF, fill_opacity=0.18, stroke_width=2,
            )
            top   = Text(node["label"], font_size=16, color=WHITE, weight=BOLD)
            bot   = Text(str(node["freq"]), font_size=13, color=C_HIGHLIGHT)
            inner = VGroup(top, bot).arrange(DOWN, buff=0.05)
        else:
            circle = Circle(
                radius=0.28, color=C_INTERNAL,
                fill_color=C_INTERNAL, fill_opacity=0.18, stroke_width=2,
            )
            inner = Text(str(node["freq"]), font_size=14, color=WHITE)

        return VGroup(circle, inner)

    # ── scene ─────────────────────────────────────────────────────────────────

    def construct(self):
        freq_step, merge_steps, code_step = self.load()
        nodes, root_id = self.build_nodes(freq_step, merge_steps, code_step)
        num_leaves, max_depth = self.compute_layout(root_id, nodes)

        mobs = {}
        for nid, node in nodes.items():
            mob = self.make_mob(node)
            mob.move_to(node["pos"])
            mobs[nid] = mob

        leaves_by_freq = sorted(
            [n for n in nodes.values() if n["isLeaf"]],
            key=lambda n: n["freq"],
        )

        # fit camera to the full tree width + some padding
        tree_w = (num_leaves - 1) * 1.3 + 3.0
        tree_h = max_depth * 1.1 + 2.5
        cam_w  = max(tree_w, 14.0)
        self.camera.frame.set_width(cam_w)
        self.camera.frame.move_to(
            np.array([0, -max_depth * 1.1 / 2, 0])
        )

        # ── 1. title ──────────────────────────────────────────────────────────
        title = Text("Huffman Tree Construction", font_size=36, color=WHITE)
        title.move_to(self.camera.frame.get_top() + DOWN * 0.5)
        self.play(FadeIn(title, shift=DOWN * 0.2), run_time=0.7)
        self.wait(0.3)

        # ── 2. leaf nodes ─────────────────────────────────────────────────────
        sub = Text("Character frequencies", font_size=22, color=GRAY_A)
        sub.move_to(title.get_bottom() + DOWN * 0.3)
        self.play(FadeIn(sub), run_time=0.4)

        self.play(
            LaggedStart(
                *[FadeIn(mobs[n["id"]], scale=0.5) for n in leaves_by_freq],
                lag_ratio=0.07,
            ),
            run_time=2.2,
        )
        self.wait(0.6)
        self.play(FadeOut(sub), run_time=0.3)

        # ── 3. build tree ─────────────────────────────────────────────────────
        sub2 = Text("Building the Huffman tree…", font_size=22, color=GRAY_A)
        sub2.move_to(title.get_bottom() + DOWN * 0.3)
        self.play(FadeIn(sub2), run_time=0.3)

        n_merges = len(merge_steps)

        for i, merge in enumerate(merge_steps):
            lid = merge["left"]["id"]
            rid = merge["right"]["id"]
            pid = merge["parent"]["id"]

            # slow down for last 6 merges so viewer can follow
            if i < n_merges - 6:
                rt = 0.10
            elif i < n_merges - 2:
                rt = 0.40
            else:
                rt = 0.70

            lpos = nodes[lid]["pos"]
            rpos = nodes[rid]["pos"]
            ppos = nodes[pid]["pos"]

            left_edge  = Line(ppos, lpos, color=C_EDGE, stroke_width=1.8, z_index=-1)
            right_edge = Line(ppos, rpos, color=C_EDGE, stroke_width=1.8, z_index=-1)

            l_circle = mobs[lid][0]
            r_circle = mobs[rid][0]
            l_color  = C_LEAF if nodes[lid]["isLeaf"] else C_INTERNAL
            r_color  = C_LEAF if nodes[rid]["isLeaf"] else C_INTERNAL

            self.play(
                l_circle.animate.set_color(C_HIGHLIGHT),
                r_circle.animate.set_color(C_HIGHLIGHT),
                run_time=rt * 0.35,
            )
            self.play(
                Create(left_edge),
                Create(right_edge),
                FadeIn(mobs[pid], scale=0.4),
                l_circle.animate.set_color(l_color),
                r_circle.animate.set_color(r_color),
                run_time=rt,
            )

        self.play(FadeOut(sub2), run_time=0.3)
        self.wait(0.8)

        # ── 4. Huffman codes ──────────────────────────────────────────────────
        sub3 = Text("Huffman codes", font_size=22, color=GRAY_A)
        sub3.move_to(title.get_bottom() + DOWN * 0.3)
        self.play(FadeIn(sub3), run_time=0.3)

        code_mobs = []
        for node in nodes.values():
            if node["isLeaf"] and node["code"]:
                cm = Text(node["code"], font_size=11, color=C_CODE)
                cm.next_to(mobs[node["id"]], DOWN, buff=0.12)
                code_mobs.append(cm)

        self.play(
            LaggedStart(*[FadeIn(cm) for cm in code_mobs], lag_ratio=0.04),
            run_time=1.5,
        )
        self.wait(3)
        self.play(FadeOut(sub3))
        self.wait(0.5)

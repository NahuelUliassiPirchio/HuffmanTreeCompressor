"""
Huffman Tree Construction — Manim animation
============================================
Usage:
    cd <project-root>
    echo "abracadabra" > demo.txt
    ./build/huffman --export animation/steps.json demo.txt
    cd animation
    manim -pql huffman.py HuffmanAnimation      # low quality preview
    manim -pqh huffman.py HuffmanAnimation      # 1080p60 final

Tip: use a short input (≤ 20 unique chars) for a readable tree.
"""
from manim import *
import json, os

JSON_PATH = os.getenv("HUFFMAN_JSON", "steps.json")

# ── palette ───────────────────────────────────────────────────────────────────
CHAR_PALETTE = [
    ManimColor("#E74C3C"), ManimColor("#3498DB"), ManimColor("#2ECC71"),
    ManimColor("#F39C12"), ManimColor("#9B59B6"), ManimColor("#1ABC9C"),
    ManimColor("#E67E22"), ManimColor("#E91E63"), ManimColor("#00BCD4"),
    ManimColor("#8BC34A"),
]
C_LEAF     = ManimColor("#4CAF50")
C_INT      = ManimColor("#2196F3")
C_HL       = ManimColor("#FFC107")
C_EDGE     = ManimColor("#455A64")
C_CODE     = ManimColor("#FF9800")
C_BIT_L    = ManimColor("#66BB6A")   # green  — left  (0)
C_BIT_R    = ManimColor("#EF5350")   # red    — right (1)


def char_label(code, ch):
    if code == 10: return "\\n"
    if code == 32: return "SP"
    if code == 9:  return "\\t"
    return ch if ch else f"#{code}"


# ══════════════════════════════════════════════════════════════════════════════

class HuffmanAnimation(MovingCameraScene):

    # ── entry point ───────────────────────────────────────────────────────────

    def construct(self):
        steps = self._load()

        freq_step   = next(s for s in steps if s["type"] == "frequency_table")
        merge_steps = [s for s in steps if s["type"] == "merge"]
        code_step   = next(s for s in steps if s["type"] == "code_table")
        input_step  = next((s for s in steps if s["type"] == "input"), None)

        nodes   = self._build_nodes(freq_step, merge_steps, code_step)
        root_id = merge_steps[-1]["parent"]["id"]

        leaves = sorted([n for n in nodes.values() if n["isLeaf"]], key=lambda n: n["freq"])
        char_color = {n["id"]: CHAR_PALETTE[i % len(CHAR_PALETTE)] for i, n in enumerate(leaves)}

        num_leaves, max_depth = self._layout(root_id, nodes)

        mobs = {}
        for nid, node in nodes.items():
            mob = self._make_node(node, char_color.get(nid))
            mob.move_to(node["pos"])
            mobs[nid] = mob

        self.edge_mobs = {}   # {(parent_id, child_id): Line}

        # camera: fit the tree (message and bits will be placed outside later)
        tree_w = max((num_leaves - 1) * 1.3 + 3.0, 12.0)
        tree_cy = -max_depth * 1.1 / 2
        self.camera.frame.set_width(tree_w)
        self.camera.frame.move_to([0, tree_cy, 0])

        title = Text("Huffman Tree Construction", font_size=34, color=WHITE)
        title.move_to(self.camera.frame.get_top() + DOWN * 0.45)
        self.play(FadeIn(title, shift=DOWN * 0.2), run_time=0.6)

        # ── 1. input message ─────────────────────────────────────────────────
        if input_step:
            self._phase_message(input_step, char_color, nodes, title)

        # ── 2. leaf nodes ─────────────────────────────────────────────────────
        self._phase_freq_table(leaves, mobs, title)

        # ── 3. build the tree ─────────────────────────────────────────────────
        self._phase_build_tree(merge_steps, nodes, mobs, char_color, title)

        # ── 4. show Huffman codes ─────────────────────────────────────────────
        code_mobs = self._phase_show_codes(nodes, mobs, title)

        if not input_step:
            self.wait(2)
            return

        # ── 5. encoding ───────────────────────────────────────────────────────
        self._phase_encoding(input_step, nodes, mobs, code_mobs, char_color, title)

        # ── 6. decoding ───────────────────────────────────────────────────────
        self._phase_decoding(input_step, nodes, root_id, mobs, char_color, title)

    # ── phase helpers ─────────────────────────────────────────────────────────

    def _phase_message(self, input_step, char_color, nodes, title):
        msg_mobs = VGroup()
        for byte_val, ch in zip(input_step["bytes"], input_step["chars"]):
            col   = char_color.get(byte_val, WHITE)
            label = char_label(byte_val, ch or "")
            sq    = Square(side_length=0.52, color=col, fill_color=col,
                           fill_opacity=0.12, stroke_width=1.5)
            tx    = Text(label, font_size=17, color=col, weight=BOLD)
            tx.move_to(sq)
            msg_mobs.add(VGroup(sq, tx))
        msg_mobs.arrange(RIGHT, buff=0.08)

        # fit message width to camera, scale down if too wide
        cam_w = self.camera.frame.get_width()
        if msg_mobs.get_width() > cam_w - 1:
            msg_mobs.scale((cam_w - 1) / msg_mobs.get_width())

        msg_y = self.camera.frame.get_top()[1] - title.get_height() - 1.1
        msg_mobs.move_to([0, msg_y, 0])

        lbl = Text("Input message", font_size=18, color=GRAY_A)
        lbl.next_to(msg_mobs, UP, buff=0.12)

        self.play(
            FadeIn(lbl),
            LaggedStart(*[FadeIn(b, scale=0.6) for b in msg_mobs], lag_ratio=0.06),
            run_time=1.8,
        )
        self.wait(0.5)

        # scan through the message and count frequencies
        self._phase_count_frequencies(input_step, char_color, msg_mobs)

        self.play(FadeOut(lbl), FadeOut(msg_mobs))

    def _phase_count_frequencies(self, input_step, char_color, msg_mobs):
        """Scan the message with a cursor and animate incrementing frequency counters."""
        input_bytes = input_step["bytes"]
        input_chars = input_step["chars"]
        byte_to_ch  = {b: c for b, c in zip(input_bytes, input_chars)}

        # unique bytes in order of first appearance
        unique_bytes = list(dict.fromkeys(input_bytes))

        # build a counter box per unique character
        freq_counts = {b: 0 for b in unique_bytes}
        count_texts = {}   # byte_val -> the Text mob holding the running count

        counter_group = VGroup()
        for b in unique_bytes:
            col    = char_color.get(b, WHITE)
            ch_str = char_label(b, byte_to_ch.get(b) or "")
            sq     = Square(side_length=0.46, color=col, fill_color=col,
                            fill_opacity=0.12, stroke_width=1.5)
            char_t = Text(ch_str, font_size=13, color=col, weight=BOLD)
            count_t = Text("0", font_size=13, color=WHITE)
            char_t.move_to(sq.get_center() + UP * 0.10)
            count_t.move_to(sq.get_center() + DOWN * 0.10)
            count_texts[b] = count_t
            counter_group.add(VGroup(sq, char_t, count_t))

        counter_group.arrange(RIGHT, buff=0.14)
        cam_w = self.camera.frame.get_width()
        if counter_group.get_width() > cam_w - 1:
            counter_group.scale((cam_w - 1) / counter_group.get_width())

        count_y = msg_mobs.get_bottom()[1] - 0.70
        counter_group.move_to([0, count_y, 0])

        freq_lbl = Text("Counting frequencies…", font_size=16, color=GRAY_A)
        freq_lbl.next_to(counter_group, UP, buff=0.10)

        self.play(FadeIn(freq_lbl), FadeIn(counter_group), run_time=0.5)

        cursor = SurroundingRectangle(msg_mobs[0], color=WHITE, buff=0.04, stroke_width=1.5)
        self.play(Create(cursor), run_time=0.3)

        for i, b in enumerate(input_bytes):
            col = char_color.get(b, WHITE)
            freq_counts[b] += 1

            old_t = count_texts[b]
            new_t = Text(str(freq_counts[b]), font_size=13, color=col)
            new_t.move_to(old_t)

            self.play(
                cursor.animate.move_to(msg_mobs[i].get_center()),
                msg_mobs[i][0].animate.set_fill(col, opacity=0.50),
                Transform(old_t, new_t),
                run_time=0.20,
            )
            self.play(msg_mobs[i][0].animate.set_fill(col, opacity=0.12), run_time=0.10)

        self.play(FadeOut(cursor), run_time=0.3)
        self.wait(0.6)
        self.play(FadeOut(freq_lbl), FadeOut(counter_group), run_time=0.4)

    def _phase_freq_table(self, leaves, mobs, title):
        sub = self._sub(title, "Character frequencies")
        self.play(
            FadeIn(sub),
            LaggedStart(*[FadeIn(mobs[n["id"]], scale=0.5) for n in leaves], lag_ratio=0.09),
            run_time=2.0,
        )
        self.wait(0.5)
        self.play(FadeOut(sub))

    def _phase_build_tree(self, merge_steps, nodes, mobs, char_color, title):
        sub = self._sub(title, "Building the Huffman tree…")
        self.play(FadeIn(sub))

        n = len(merge_steps)
        for i, merge in enumerate(merge_steps):
            lid, rid, pid = merge["left"]["id"], merge["right"]["id"], merge["parent"]["id"]
            rt = 0.10 if i < n - 6 else (0.38 if i < n - 2 else 0.60)

            le = Line(nodes[pid]["pos"], nodes[lid]["pos"], color=C_EDGE, stroke_width=1.8, z_index=-1)
            re = Line(nodes[pid]["pos"], nodes[rid]["pos"], color=C_EDGE, stroke_width=1.8, z_index=-1)
            self.edge_mobs[(pid, lid)] = le
            self.edge_mobs[(pid, rid)] = re

            l_lbl = self._edge_bit_label(nodes[pid]["pos"], nodes[lid]["pos"], "0", C_BIT_L)
            r_lbl = self._edge_bit_label(nodes[pid]["pos"], nodes[rid]["pos"], "1", C_BIT_R)

            lc = char_color.get(lid, C_INT)
            rc = char_color.get(rid, C_INT)

            self.play(
                mobs[lid][0].animate.set_color(C_HL),
                mobs[rid][0].animate.set_color(C_HL),
                run_time=rt * 0.3,
            )
            self.play(
                Create(le), Create(re),
                FadeIn(l_lbl), FadeIn(r_lbl),
                FadeIn(mobs[pid], scale=0.4),
                mobs[lid][0].animate.set_color(lc),
                mobs[rid][0].animate.set_color(rc),
                run_time=rt,
            )

        self.play(FadeOut(sub))
        self.wait(0.6)

    def _phase_show_codes(self, nodes, mobs, title):
        sub = self._sub(title, "Huffman codes")
        code_mobs = {}
        for node in nodes.values():
            if node["isLeaf"] and node["code"]:
                cm = Text(node["code"], font_size=11, color=C_CODE)
                cm.next_to(mobs[node["id"]], DOWN, buff=0.12)
                code_mobs[node["id"]] = cm

        self.play(
            FadeIn(sub),
            LaggedStart(*[FadeIn(cm) for cm in code_mobs.values()], lag_ratio=0.05),
            run_time=1.4,
        )
        self.wait(1.2)
        self.play(FadeOut(sub))
        return code_mobs

    def _phase_encoding(self, input_step, nodes, mobs, code_mobs, char_color, title):
        """Show each input character, highlight its leaf, append its bits."""
        input_bytes  = input_step["bytes"]
        input_chars  = input_step["chars"]
        encoded_bits = input_step["encodedBits"]

        sub = self._sub(title, "Encoding: character → bits")
        self.play(FadeIn(sub))

        # Build bit text objects (one per bit), grouped by character color
        bit_mobs = VGroup()
        for byte_val in input_bytes:
            code  = nodes[byte_val]["code"]
            color = char_color.get(byte_val, WHITE)
            for b in code:
                t = Text(b, font_size=15, color=color, weight=BOLD)
                bit_mobs.add(t)
        bit_mobs.arrange(RIGHT, buff=0.06)

        # Fit to camera width
        cam_w = self.camera.frame.get_width()
        if bit_mobs.get_width() > cam_w - 1.5:
            bit_mobs.scale((cam_w - 1.5) / bit_mobs.get_width())

        leaf_bottom = min(n["pos"][1] for n in nodes.values() if n["isLeaf"])
        enc_y = leaf_bottom - 1.0

        # Expand camera down to show bit row
        new_cam_h = self.camera.frame.get_height() + 1.4
        new_cy    = self.camera.frame.get_center()[1] - 0.7
        self.play(
            self.camera.frame.animate.set_height(new_cam_h).move_to([0, new_cy, 0]),
            run_time=0.5,
        )

        enc_label = Text("Encoded:", font_size=15, color=GRAY_A)
        bit_mobs.move_to([0, enc_y, 0])
        enc_label.next_to(bit_mobs, LEFT, buff=0.25)
        self.play(FadeIn(enc_label))

        # Animate char by char
        bit_offset = 0
        for byte_val, ch in zip(input_bytes, input_chars):
            code  = nodes[byte_val]["code"]
            color = char_color.get(byte_val, WHITE)
            cm    = code_mobs.get(byte_val)

            # Highlight leaf
            self.play(
                mobs[byte_val][0].animate.set_color(WHITE),
                *([] if cm is None else [cm.animate.set_color(WHITE)]),
                run_time=0.18,
            )

            # Bits appear
            chunk = bit_mobs[bit_offset : bit_offset + len(code)]
            self.play(
                LaggedStart(*[FadeIn(b, scale=0.5) for b in chunk], lag_ratio=0.06),
                run_time=max(0.15, 0.07 * len(code)),
            )
            bit_offset += len(code)

            # Restore leaf
            self.play(
                mobs[byte_val][0].animate.set_color(color),
                *([] if cm is None else [cm.animate.set_color(C_CODE)]),
                run_time=0.15,
            )

        self.wait(0.8)
        self.play(FadeOut(sub))

        # Store for decoding phase
        self._enc_label = enc_label
        self._bit_mobs  = bit_mobs
        self._enc_y     = enc_y

    def _phase_decoding(self, input_step, nodes, root_id, mobs, char_color, title):
        """Traverse the tree bit by bit to reconstruct the original message."""
        input_bytes  = input_step["bytes"]
        encoded_bits = input_step["encodedBits"]

        sub = self._sub(title, "Decoding: bits → original message")
        self.play(FadeIn(sub))

        # Expand camera for decoded row
        dec_y = self._enc_y - 0.8
        new_cam_h = self.camera.frame.get_height() + 0.9
        new_cy    = self.camera.frame.get_center()[1] - 0.45
        self.play(
            self.camera.frame.animate.set_height(new_cam_h).move_to([0, new_cy, 0]),
            run_time=0.4,
        )

        dec_label = Text("Decoded:", font_size=15, color=GRAY_A)
        dec_label.move_to([self._enc_label.get_center()[0], dec_y, 0])
        self.play(FadeIn(dec_label))

        # Cursor box over the bit string
        bit_mobs = self._bit_mobs
        cursor = SurroundingRectangle(bit_mobs[0], color=WHITE, buff=0.05, stroke_width=1.5)
        self.play(Create(cursor))

        # Build edge-direction lookup: (parent, child) -> 0 or 1
        edge_dir = {}
        for nid, node in nodes.items():
            if node["left"]:
                edge_dir[(nid, node["left"])]  = 0
                edge_dir[(nid, node["right"])] = 1

        current     = root_id
        bit_idx     = 0
        dec_x       = dec_label.get_right()[0] + 0.35
        dec_chars   = []
        active_edges = []   # edges highlighted this traversal (to restore at leaf)

        for char_idx, byte_val in enumerate(input_bytes):
            code   = nodes[byte_val]["code"]
            color  = char_color.get(byte_val, WHITE)
            is_slow = (char_idx < 3)
            rt = 0.22 if is_slow else 0.06

            for b in code:
                child = nodes[current]["left"] if b == '0' else nodes[current]["right"]
                edge  = self.edge_mobs.get((current, child))
                ec    = C_BIT_L if b == '0' else C_BIT_R

                move_cursor = cursor.animate.move_to(bit_mobs[bit_idx]) if bit_idx < len(bit_mobs) else []

                anims = [move_cursor, bit_mobs[bit_idx].animate.set_color(WHITE)]
                if edge:
                    anims.append(edge.animate.set_color(ec).set_stroke_width(3))
                    active_edges.append(edge)

                self.play(*anims, run_time=rt)
                current = child
                bit_idx += 1

            # Leaf reached: decoded char appears
            dc = Text(nodes[byte_val]["label"], font_size=20, color=color, weight=BOLD)
            dc.move_to([dec_x, dec_y, 0])
            dec_chars.append(dc)
            dec_x += max(0.42, dc.get_width() + 0.15)

            restore = [
                FadeIn(dc, scale=0.5),
                mobs[byte_val][0].animate.set_color(WHITE),
            ] + [e.animate.set_color(C_EDGE).set_stroke_width(1.8) for e in active_edges]

            self.play(*restore, run_time=rt * 1.2)
            self.play(mobs[byte_val][0].animate.set_color(color), run_time=rt * 0.6)

            active_edges.clear()
            current = root_id

        self.play(FadeOut(cursor))
        self.wait(2.5)
        self.play(FadeOut(sub))
        self.wait(0.5)

    # ── data helpers ──────────────────────────────────────────────────────────

    def _load(self):
        with open(JSON_PATH) as f:
            return json.load(f)["steps"]

    def _build_nodes(self, freq_step, merge_steps, code_step):
        nodes = {}
        for leaf in freq_step["leaves"]:
            cid = leaf["charCode"]
            nodes[cid] = dict(
                id=cid, label=char_label(cid, leaf.get("char", "")),
                freq=leaf["freq"], isLeaf=True, left=None, right=None, code="",
            )
        for m in merge_steps:
            pid = m["parent"]["id"]
            nodes[pid] = dict(
                id=pid, label="", freq=m["parent"]["freq"],
                isLeaf=False, left=m["left"]["id"], right=m["right"]["id"], code="",
            )
        for entry in code_step["entries"]:
            nodes[entry["charCode"]]["code"] = entry["code"]
        return nodes

    def _layout(self, root_id, nodes, h=1.3, v=1.1):
        counter = [0]

        def place(nid, depth):
            n = nodes[nid]
            if n["left"] is None:
                n["col"] = float(counter[0]); counter[0] += 1
            else:
                place(n["left"], depth + 1); place(n["right"], depth + 1)
                n["col"] = (nodes[n["left"]]["col"] + nodes[n["right"]]["col"]) / 2
            n["depth"] = depth

        place(root_id, 0)
        nl = counter[0]
        md = max(n["depth"] for n in nodes.values())
        xo = (nl - 1) / 2 * h
        for n in nodes.values():
            n["pos"] = np.array([n["col"] * h - xo, -n["depth"] * v, 0])
        return nl, md

    def _make_node(self, node, accent=None):
        if node["isLeaf"]:
            col    = accent or C_LEAF
            circle = Circle(radius=0.38, color=col, fill_color=col, fill_opacity=0.18, stroke_width=2)
            inner  = VGroup(
                Text(node["label"], font_size=16, color=WHITE, weight=BOLD),
                Text(str(node["freq"]), font_size=13, color=C_HL),
            ).arrange(DOWN, buff=0.05)
        else:
            circle = Circle(radius=0.28, color=C_INT, fill_color=C_INT, fill_opacity=0.18, stroke_width=2)
            inner  = Text(str(node["freq"]), font_size=14, color=WHITE)
        return VGroup(circle, inner)

    def _edge_bit_label(self, p_pos, c_pos, bit_str, color):
        """Small 0/1 label near the parent end of a tree edge, offset to the side."""
        t = 0.28
        mid = (1 - t) * p_pos + t * c_pos
        d   = c_pos - p_pos
        norm = np.sqrt(d[0] ** 2 + d[1] ** 2)
        perp = (np.array([-d[1], d[0], 0]) / norm * 0.16) if norm > 0 else np.zeros(3)
        lbl  = Text(bit_str, font_size=10, color=color)
        lbl.move_to(mid + perp)
        return lbl

    def _sub(self, title, text):
        t = Text(text, font_size=19, color=GRAY_A)
        t.next_to(title, DOWN, buff=0.18)
        return t

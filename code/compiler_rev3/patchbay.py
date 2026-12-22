"""Patch bay. A Module has input and output ports and a forward formula; an invertible module also
has its reverse. A patch is a list of modules plus cables 'src.port -> dst.port'. run() resolves
the order from the cables (like a modular: signal flows where it is patched). reverse() walks the
invertible chain backwards. roundtrip() checks every invertible module returns its input."""
import numpy as np
from dataclasses import dataclass, field
from typing import Callable, Optional

@dataclass
class Module:
    name: str
    ins: tuple
    outs: tuple
    fwd: Callable                    # fwd(**ins) -> dict(outs)
    inv: Optional[Callable] = None   # inv(**outs, **held) -> dict(signal ins)
    held: tuple = ()                 # inputs the reverse needs again (control voltages: curves, grids)
    kind: str = 'signal'             # 'signal' (audio path), 'tap' (measurement), 'read' (decode), 'write' (synth)

@dataclass
class Patch:
    modules: list
    cables: list                     # 'a.port -> b.port'  or  'in.name -> b.port'
    params: dict = field(default_factory=dict)

    def _routes(self):
        R = []
        for c in self.cables:
            s, d = [x.strip() for x in c.split('->')]; R.append((s, d))
        return R

    def run(self, **sources):
        """Forward through the patch. Returns the bus: every 'module.port' value."""
        bus = {f'in.{k}': v for k, v in sources.items()}
        bus.update({f'param.{k}': v for k, v in self.params.items()})
        R = self._routes(); done = set(); M = {m.name: m for m in self.modules}
        feeds = {m.name: {d.split('.')[1]: s for s, d in R if d.split('.')[0] == m.name} for m in self.modules}
        while len(done) < len(M):
            ready = [m for m in self.modules if m.name not in done and all(feeds[m.name].get(p) in bus for p in m.ins)]
            if not ready:
                missing = {m.name: [p for p in m.ins if feeds[m.name].get(p) not in bus] for m in self.modules if m.name not in done}
                raise RuntimeError(f'unpatched or cyclic inputs: {missing}')
            for m in ready:
                out = m.fwd(**{p: bus[feeds[m.name][p]] for p in m.ins})
                for p in m.outs: bus[f'{m.name}.{p}'] = out[p]
                done.add(m.name)
        self.order = [m.name for m in self.modules if m.name in done]
        return bus

    def reverse(self, bus, start_port, value=None):
        """Walk the signal chain backwards from start_port ('module.port'), calling each module's inverse
        with the same held control voltages it used going forward. Returns the reconstructed source.
        value= sends a different signal into the same reverse chain (writing: a render goes out through
        the pump and master the song went through)."""
        R = self._routes(); M = {m.name: m for m in self.modules}
        feeds = {m.name: {d.split('.')[1]: s for s, d in R if d.split('.')[0] == m.name} for m in self.modules}
        name, port = start_port.split('.'); val = bus[start_port] if value is None else value; path = []
        while name != 'in':
            m = M[name]
            if m.inv is None: raise RuntimeError(f'{name} has no reverse; the chain cannot be decoded past it')
            sig_in = m.ins[0]
            back = m.inv(**{port: val}, **{p: (bus[feeds[name][p]] if p in feeds[name] else bus[f'{name}.{p}']) for p in m.held})
            val = back[sig_in]; path.append(name); name, port = feeds[name][sig_in].split('.')
        return val, path

    def roundtrip(self, bus):
        """For each invertible module: run its reverse on its own forward output; report the error."""
        R = self._routes(); out = {}
        feeds = {m.name: {d.split('.')[1]: s for s, d in R if d.split('.')[0] == m.name} for m in self.modules}
        for m in self.modules:
            if m.inv is None: continue
            sig_in = m.ins[0]; x = bus[feeds[m.name][sig_in]]
            back = m.inv(**{m.outs[0]: bus[f'{m.name}.{m.outs[0]}']}, **{p: (bus[feeds[m.name][p]] if p in feeds[m.name] else bus[f'{m.name}.{p}']) for p in m.held})[sig_in]
            out[m.name] = float(np.max(np.abs(back - x)) / (np.max(np.abs(x)) + 1e-30))
        return out

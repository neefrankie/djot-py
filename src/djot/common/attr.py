from collections import defaultdict
from typing import Dict, Iterator, List, Optional, Tuple

from djot.common import unescape_djot
from .string import newline_to_space


class AttrBuilder:
    __slots__ = ('_data', '_last_attr_key')

    def __init__(self, initial: Dict[str, str] | None = None):
        self._data: Dict[str, List[str]] = defaultdict(list)
        # record the key currently being processed.
        # key/value is split in event generation, so
        # you don't know which key a value belongs to.
        # They are eseentially async.
        self._last_attr_key: Optional[str] = None

        if initial:
            for k, v in initial.items():
                self._data[k] = [v]

    @property
    def is_empty(self) -> bool:
        return not bool(self._data)

    def __contains__(self, key: str) -> bool:
            return key in self._data
    
    def __getitem__(self, key: str) -> str:
        values = self._data[key]
        if key == "class":
            return " ".join(values)

        return values[-1]

    def __setitem__(self, key: str, val: str):
        match key:
            case 'class':
                self._data['class'].append(val)
            case _:
                self._data[key] = [val]

    def get(self, key: str, default: str | None = None) -> str | None:
        """读取属性值：class 特殊连接，其余 key 只取最新值"""
        values = self._data.get(key)
        if not values:
            return default
        
        if key == "class":
            return " ".join(values)
        
        return values[-1]

    def items(self) -> Iterator[Tuple[str, str]]:
        for k, v_list in self._data.items():
            if not v_list:
                continue
            if k == "class":
                yield k, ' '.join(v_list)
            else:
                yield k, v_list[-1]

    def update(self, m: Dict[str, str]):
        for k, v in m.items():
            self._data[k].append(v)
            
    def reset(self):
        self._data.clear()
        self._last_attr_key = None

    def set_key(self, key: str):
        self._last_attr_key = key
        self._data[key] = []

    def set_val(self, val: str):
        val = newline_to_space(val)
        val = unescape_djot(val)
        if self._last_attr_key:
            self._data[self._last_attr_key] = [val]
        else:
            raise Exception('Encountered value without key')

    def transfer(self, target: 'AttrBuilder'):
        for k, v_list in self._data.items():
            target._data[k].extend(v_list)

        self.reset()

    def deliver(self, target: Dict[str, str]):
        for k, v in self.items():
            if k == 'class' and k in target:
                target[k] += f'{target[k]} {v}'
            else:
                target[k] = v

        self.reset()

    

    def build(self) -> Dict[str, str] | None:
        if not self._data:
            return None
        return dict(self.items())
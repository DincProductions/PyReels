"""Stable scene identities. Editor and evaluator operate on the same data."""
from dataclasses import dataclass,field
from uuid import UUID,uuid5,uuid4,NAMESPACE_URL
from copy import deepcopy
import numpy as np

@dataclass
class Node:
    name:str
    data:dict=field(default_factory=dict)
    parent:str|None=None
    uid:str=field(default_factory=lambda:str(uuid4()))

class Graph:
    def __init__(self):
        self.nodes={}
    def add(self,node):
        UUID(node.uid)
        if node.uid in self.nodes:raise ValueError('Duplicate UUID')
        if node.parent is not None and node.parent not in self.nodes:raise KeyError(node.parent)
        self.nodes[node.uid]=node
        return node.uid
    def reparent(self,uid,parent):
        cursor=parent
        while cursor is not None:
            if cursor==uid:raise ValueError('Hierarchy cycle')
            cursor=self.nodes[cursor].parent
        self.nodes[uid].parent=parent
    def world(self,uid):
        result=np.eye(4,dtype='f4')
        while uid is not None:
            node=self.nodes[uid]
            if 'matrix' in node.data:
                result=np.asarray(node.data['matrix'],dtype='f4').reshape(4,4)@result
            uid=node.parent
        return result
    def children(self,parent):
        return (v for v in self.nodes.values() if v.parent==parent)
    def mask(self,uid):
        # Float32 can exactly represent all nonzero 24-bit IDs.
        return 1+UUID(uid).int%16777215
    @classmethod
    def shots(cls,data):
        graph=cls()
        def add(record,path,name,parent=None):
            key=record.setdefault('uuid',str(uuid5(NAMESPACE_URL,'pyreels/'+path)))
            return graph.add(Node(name,record,parent,key))
        for i,s in enumerate(data['shots']):
            sid=add(s,str(i),s.get('title',f'Shot {i+1}'))
            add(s['camera'],sid+'/camera','camera',sid)
            for role in ('actors','assets'):
                for j,item in enumerate(s.get(role,[])):
                    iid=item.setdefault('id',f'{role}_{j}')
                    add(item,sid+'/'+role+'/'+iid,iid,sid)
        masks=[graph.mask(uid) for uid in graph.nodes]
        if len(set(masks))!=len(masks):raise ValueError('Mask ID collision. Assign a different UUID.')
        return graph

@dataclass
class Edit:
    target:dict
    before:dict
    after:dict
    name:str='Edit'
    def apply(self,state):
        self.target.clear()
        self.target.update(deepcopy(state))
    def do(self):self.apply(self.after)
    def undo(self):self.apply(self.before)

@dataclass
class Group:
    edits:list
    name:str='Group'
    def do(self):
        for edit in self.edits:edit.do()
    def undo(self):
        for edit in reversed(self.edits):edit.undo()

class History:
    def __init__(self,limit=120):
        self.past=[]
        self.future=[]
        self.limit=limit
    def execute(self,cmd):
        cmd.do()
        self.past.append(cmd)
        self.past=self.past[-self.limit:]
        self.future.clear()
    def record(self,target,previous,name='Edit'):
        self.execute(Edit(target,previous,deepcopy(target),name))
    def undo(self):
        if not self.past:return False
        cmd=self.past.pop()
        cmd.undo()
        self.future.append(cmd)
        return True
    def redo(self):
        if not self.future:return False
        cmd=self.future.pop()
        cmd.do()
        self.past.append(cmd)
        return True

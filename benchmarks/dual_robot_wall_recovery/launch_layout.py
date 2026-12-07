"""Keep sensing/execution/stop endpoints alive after a planning launch exits."""
import copy,xml.etree.ElementTree as E

def split_execution(stack):
 execution=copy.deepcopy(stack)
 for g in execution.findall('group'):
  for n in list(g.findall('node')):
   if n.get('name')=='topo_planner_node':g.remove(n)
 for g in stack.findall('group'):
  for n in list(g.findall('node')):
   if n.get('name')!='topo_planner_node':g.remove(n)
 return execution

def merged_stack(out):
 root=E.parse(out/'frozen/stack.launch').getroot()
 execution=E.parse(out/'frozen/execution.launch').getroot()
 for group in execution.findall('group'):
  target=root.find('group[@ns="'+group.get('ns')+'"]')
  for n in group.findall('node'):target.append(copy.deepcopy(n))
 return root

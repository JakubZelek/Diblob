
# Diblob

Diblob is a lightweight Python package for test case coverage of directed graphs (digraphs), with a focus on SESE graphs (Single Entry, Single Exit — graphs with one source and one sink). It is primarily developed for testing purposes and provides a simple, dependency-free solution built entirely on standard Python data structures.

## Overview

The package focuses on JSON-based representations of digraphs, enabling intuitive and flexible operations. It provides functionality to:
- Treat a subgraph as a node for higher-level abstractions. 
- Extract subgraphs for further analysis or processing.
- Generate test coverage based on multiple criteria ([Go to Testing Criterions](#testing-criterions)):
  - Node Coverage (test cases streaming),
  - Edge Coverage (including various variants, see [papier](http://sciencedirect.com/science/article/abs/pii/S0957417425008383))
  - [Constrained edge coverage (FPT algorithms and worked examples)](#constrained-edge-coverage),
  - NSwitch Coverage,
  - Cycle Coverage (test cases streaming),
  - Simple Paths Coverage (test cases streaming, separated from simple cycles),
  - Prime Path Coverage (test cases streaming),
  - Acyclic Path (NPath) Coverage (test cases streaming).


## Installation
Package requires python with version >= 3.10.
- The package can be installed using [pip](https://pypi.org/project/diblob/) (`pip install diblob`).
- For the packages necessary only for testing, use `pip install -r requirements.txt`.

# Structure of the solution

The core of Diblob revolves around its data structure, managed by the GraphManager. Operations within Diblob are executed on Node, Edge, and Blob components.


<img width="518" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/1e5394ca-ac78-4e3c-90f7-948bb9a338be">


## Node
The Node representation in digraph, that consists of the following fields:

- `node_id`: The identifier for the node used by GraphManager.
- `diblob_id`: The identifier of the diblob where the node is located.
- `incoming_nodes`: A list of node identifiers (tails of the edges for which the node is the head).
- `outgoing_nodes`: A list of node identifiers (heads of the edges for which the node is the tail).

Both incoming and outgoing nodes can be redundant, as pseudographs are accommodated as well.

## Edge
The representation of an edge in a digraph:
 - `path`: A list of node IDs that the edge connects.

## Diblob
The representation of a diblob within a digraph:
- `diblob_id`: The identifier for the diblob, used by GraphManager.
- `parent_id`: The identifier of the parent diblob to this diblob.
- `children`: IDs of diblobs that are children of this diblob.
- `nodes`: diblob IDs contained within this diblob.

Diblobs sharing the same graph form a tree-based structure. Furthermore, the entire graph is treated as a diblob (root_id).

<img width="760" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/04efed64-f957-4feb-81f9-ac2af97a2034">

## Examples

A digraph data structure can be created as follows:
```python
from diblob import DigraphManager

digraph_dict = {"B0": {"A": ["B", "F"],
                       "B": ["C", "D", "E"],
                       "C": ["D"],
                       "D": ["E", "F", "G"],
                       "E": ["F", "A"],
                       "F": ["G", "B"],
                       "G": ["A", "D"]}}

digraph_manager = DigraphManager(digraph_dict)
```
Note that digraphs stored in a JSON files can be easily loaded using json.load and applied as the inputs to the DigraphManager.
To illustrate, let's create blobs B1 and B2 in the digraph, each containing specific nodes. 
Blob B1 will include nodes A and B, while B2 will encompass nodes C, D, and E:

```python
from diblob import tools

digraph_manager.gather('B1', {'A', 'B'})
digraph_manager.gather('B2', {'C', 'D', 'E'})

tools.display_digraph(digraph_manager('B0'))
```
The result is as follows (where display_digraph is a helper function used for printing a human-friendly output in Python):
```json
{
"B0": {
    "B1": {
        "B": [{"B2": ["C", "D", "E"]}],
        "A": ["B", {"B0": ["F"]}],
    },
    "B2": {
        "C": ["D"],
        "D": ["E", {"B0": ["F", "G"]}],
        "E": [{"B0": ["F"]}, {"B1": ["A"]}],
    },
    "F": ["G", {"B1": ["B"]}],
    "G": [{"B1": ["A"]}, {"B2": ["D"]}],
},
}
```
Now, let's compress the created diblobs into nodes:
```python
digraph_manager.compress_diblob('B1')
digraph_manager.compress_diblob('B2')

tools.display_digraph(digraph_manager('B0'))
```
The result is as follows:
```json
{
"B0": {
    "F": ["G", "B1"],
    "B2": ["F", "B1", "G", "F"],
    "B1": ["F", "B2", "B2", "B2"],
    "G": ["B1", "B2"],
},
}
```
# Documentation
The Diblob package is composed of the following modules:
- `components`: Utilized by the Graph Manager, this module includes node, edge, and diblob components.
- `digraph_manager`: Serves as the core of the proposed data structure.
- `factory`: Provides examples of using the graph_manager for creating more complex digraphs.
- `algorithms`: Contains examples of employing Diblob with basic digraph algorithms such as DFS, DFSA (a modified version of DFS), and the Dijkstra algorithm.
- `exceptions`: Defines exceptions that are utilized across the modules.
- `tools`: Offers utilities for convenient work with digraphs.
- `testing_criterions`: Contains test coverage algorithms for test suits generation.


Within the entire package, methods prefixed with an underscore ('_') are intended for internal use by the GraphManager.

# Components
Components are utilized by the GraphManager for the creation of the data structure, which consists of instances of the Node, Edge, and Diblob classes.

## Node
Node Representation in a Digraph:
Nodes in a digraph can have overlapping incoming and outgoing nodes, accommodating pseudographs as well.

### Fields
- `node_id`: The identifier of the node, used by GraphManager.
- `diblob_id`: The identifier of the diblob in which the node is located.
- `incoming_nodes`: A list of node IDs (tails of the edges for which this node is the head).
- `outgoing_nodes`: A list of node IDs (heads of the edges for which this node is the tail).
### Methods
- `get_incoming_edges(self)`: Returns a set of edge IDs where the node is the head.
- `get_outgoing_edges(self)`: Returns a set of edge IDs where the node is the tail.
- `incoming_dim(self)`: Returns the number of incoming nodes.
- `outgoing_dim(self)`: Returns the number of outgoing nodes.
- `_add_incoming(self, node_id: str)`: Adds a new node_id to incoming_nodes.
- `_add_outgoing(self, node_id: str)`: Adds a new node_id to outgoing_nodes.
- `_rm_incoming(self, node_id: str)`: Removes a node_id from incoming_nodes.
- `_rm_outgoing(self, node_id: str)`: Removes a node_id from outgoing_nodes.

## Edge
Edge Representation in a Digraph:
This representation allows for treating certain types of paths as a single edge, 
facilitating more efficient and simplified graph analyses.

### Fields

 - `path`: A list of node IDs that constitute the sequence of nodes this edge traverses.

The path is maintained as a list, enabling the treatment of a chain of node IDs as a single edge. 
This approach is particularly useful in operations like `compress_edges`, where multiple consecutive edges are consolidated into one for simplified graph representation.

<img width="521" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/048eaba4-e8f2-4940-9312-c2edb72804b7">

### Methods
- `get_tail_and_head(self)`: Returns the tail and head nodes of the edge, indicating the direction of traversal.
- `get_id(self)`: Returns the edge_id, uniquely identifying the edge by its head and tail nodes.
- `_reverse(self)`: Reverses the order of nodes in the path field, effectively inverting the direction of the edge.
## Diblob

### Fields
Diblob Representation in a Digraph:

- `diblob_id`: The unique identifier for the diblob, utilized by GraphManager.
- `parent_id`: The identifier of the parent diblob, establishing a hierarchical relationship within the graph.
- `children`: A list of identifiers for diblobs that are children of this diblob, further defining the structure of the graph.
- `nodes`: A list of node IDs (or diblob IDs) that are contained within this diblob, representing the diblob's internal structure.

### Methods

- `_add_children(self, *child_ids: tuple[str])`: Adds one or more diblob_ids to the diblob, expanding its child elements.
- `_add_nodes(self, *node_ids: tuple[str])`: Incorporates one or more node_ids into the diblob, enhancing its internal structure.
# Digraph Manager
The Digraph Manager is at the heart of the package, overseeing the management of the data structure. It is crucial for the entire package's functionality. To create an instance of `DigraphManager`, a dictionary representation of the digraph is required, such as:
```python
digraph_dict = {
               "B0": {
                   "B1": {
                       "B": [{"B2": ["C", "D", "E"]}],
                       "A": ["B", {"B0": ["F"]}],
                   },
                   "B2": {
                       "C": ["D"],
                       "D": ["E", {"B0": ["F", "G"]}],
                       "E": [{"B0": ["F"]}, {"B1": ["A"]}],
                   },
                   "F": ["G", {"B1": ["B"]}],
                   "G": [{"B1": ["A"]}, {"B2": ["D"]}],
               },
               }

graph_manager = GraphManager(digraph_dict)
```
As a result, the following digraph has been created:

<img width="469" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/642c8ca9-027b-47a3-acd2-6775bb359dd9">



### Fields
- `diblobs`: A dictionary where each key-value pair corresponds to diblob_id and its associated Diblob object, respectively. This includes `B0`, `B1`, and `B2` as shown in the diagram.
- `nodes`: A dictionary where each key-value pair corresponds to node_id and its associated Node object, respectively. This includes nodes `A`, `B`, `C`, `D`, `E`, `F`, and `G` as depicted in the diagram.
- `edges`: A dictionary where each key-value pair corresponds to node_id and a list of Edge objects, respectively. A list is used to accommodate multiple edges sharing the same head and tail, encapsulating edges `AB`, `AF`, `BC`, `BD`, `BE`, `CD`, `DE`, `DF`, `DG`, `FB`, `FG`, and `GA` as illustrated in the diagram.
- `root_diblob_id`: The root `diblob_id` representing the entire digraph. Even if the digraph contains no internal diblobs, the entire graph is treated as a single diblob (`B0` in the diagram)..

### Methods
- `construct(self, diblob_id: str, graph_dict_representation: dict, gather_dict: dict, edges_to_connect: list[str])`
  - `diblob_id: str`: The ID of the diblob being considered (for recursion).
  - `graph_dict_representation: dict`: The provided dictionary representation of the digraph.
  - `gather_dict: dict` A dictionary used to accumulate the results of recursion.
  - `edges_to_connect: list[str]`: A list of edge IDs to be connected during the digraph's construction.
<br /><br />  Constructs a diblob using recursion. This helper function is utilized in the __init__ method for diblob construction.
- `get_diblobs_common_ancestor(self, diblob_id1: str, diblob_id2: str)`
  - `diblob_id1: str`: The ID of the first diblob.
  - `diblob_id2: str`: The ID of the second diblob.
<br /><br /> Returns the `diblob_id` of the common ancestor of two diblobs, based on their IDs. Diblobs are structured as a tree.
- `get_diblob_descendants(self, diblob_id: str)`
  - `diblob_id: str`: The ID of the diblob whose descendants are being searched.
<br /><br /> Returns a set of diblob_ids that are descendants in the subtree for which the diblob with the given diblob_id is the root.
- `get_diblob_edges(self, diblob_id: str)`
  - `diblob_id: str`: The ID of the diblob being considered.
<br /><br /> Returns a set of all edge IDs, incoming edge IDs, outgoing edge IDs, and the set of diblob descendants for the specified diblob_id. This method also has side effects on the considered diblob.
- `is_diblob_ancestor(self, potential_ancestors: set, diblob_id: str)`
  - `potential_ancestors: set`: A set of IDs of potential ancestor diblobs.
  - `diblob_id: str`: The ID of the diblob being considered.
<br /><br /> Validates whether a diblob with the given diblob_id is an ancestor among the provided potential ancestors.
- `flatten(self, *diblob_ids: tuple[str])`
  - `*diblob_ids: tuple[str]`: IDs of the diblobs to be flattened.
<br /><br /> Flattens the structure by removing diblobs with the provided IDs. Note that removing a diblob does not imply the deletion of its nodes; instead, nodes are transferred to the diblob's direct ancestor. The root diblob cannot be flattened.

  <img width="966" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/2fce8b1b-4668-48c6-afe3-1a9849700106">



- `gather(self, new_diblob_id: str, node_ids: set[str])`
  - `new_diblob_id: str`: The ID of the new diblob that will be created.
  - `node_ids: set[str]`: The IDs of the nodes that will be included in the new diblob.
 <br /><br /> Accumulates nodes and existing diblobs into a new diblob specified by new_diblob_id.
  
<img width="1056" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/96e93370-fc6f-4c0d-8002-d5f930dd8e0a">


- `compress_diblob(self, diblob_id: str)`
  - `diblob_id: str`: The ID of the Diblob that is to be compressed.
 <br /><br /> This method compresses the specified Diblob into a single node, effectively consolidating its structure for simplified representation:

<img width="939" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/589d935f-0dab-49c7-aec3-22be0be92404">

- `join_diblobs(self, diblob_fst_id: str, diblob_snd_id: str, join_id: str)`
  - `diblob_fst_id: str`: The ID of the first Diblob that is to be joined.
  - `diblob_snd_id: str`: The ID of the second Diblob that is to be compressed.
  - `join_id: str`: The ID of the joined Diblob.
 <br /><br /> This method join two diblobs which have the same `parent_id`:

<img width="1028" alt="image" src="https://github.com/JakubZelek/Diblob/assets/72871011/a74ecf81-bee4-4e81-b598-e890fa14ec21">

- `merge_edges(self, edge_1: Edge, edge_2: Edge)`
  - `edge_1: Edge`: The first edge to be merged.
  - `edge_2: Edge`: The second edge to be merged.
 <br /><br /> Merges two compatible edges into one, provided the head of edge_1 is the same as the tail of edge_2, and edge_2 has exactly one incoming and one outgoing edge.
- `get_multiple_edge_ids(self, *edge_ids : tuple[str])`
  - `*edge_ids : tuple[str]`: The edge IDs for which the operation will be performed.
<br /><br /> Returns a list of edge IDs, including every occurrence of the specified edges.
- `remove_edges(self, *edges: tuple[Edge])`
  - `*edges: tuple[Edge]`: The edges to be removed.
<br /><br /> Removes the specified edges from the digraph. This method operates directly on edge objects, not on edge IDs.
- `connect_nodes(self, *edge_ids: tuple[str])`
  - `*edge_ids: tuple[str]`: Pairs of node IDs for which edges will be created.
<br /><br /> Creates edges between pairs of nodes.
- `remove_nodes(self, *nodes: tuple[Node])`
  - `*nodes: tuple[Node]`: The nodes to be removed.
<br /><br /> Removes the specified nodes from the digraph. This method operates directly on node objects, not on node IDs.
- `add_nodes(self, *node_ids: tuple[str], diblob_id: str=None)`
  - `*node_ids: tuple[str]`: The node IDs to be added.
  - `diblob_id: str`: The diblob ID where the nodes will be placed. If not provided, nodes are added to the root diblob.
<br /><br /> Adds nodes to the digraph. Optionally, a diblob_id can be specified to place the nodes within a specific diblob; otherwise, they are added to the root.
- `compress_edges(self)` - Compresses edges in the digraph by accumulating nodes where both the number of incoming and outgoing nodes is exactly one.
  
<img width="596" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/e1447975-5ad3-49b0-96d9-d9c17131063e">

- `decompress_edges(self)` Performs the reverse operation of `compress_edges`.
  
<img width="605" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/4b066d0f-3e08-46e2-bd61-e0742ecf10d4">

- `inject(self, digraph_manager: GraphManager, node_id: str)`
  - `digraph_manager: DiraphManager`: The digraph that will be injected.
  - `node_id`: The ID of the node that will be replaced by the injected digraph.
<br /><br /> Incorporates another GraphManager instance into the current digraph by replacing a specified node with the entire structure of the other digraph:

<img width="1075" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/614e76e0-9a33-46d0-9439-397f29324d11">


- `decouple_edges(self)`: Transforms a pseudograph into a digraph by decoupling edges.

<img width="814" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/23f69820-fcc8-4b44-880c-b92c49c521b3">

- `reverse_edges(self, *edges: tuple[Edge])`
- `*edges: tuple[Edge]`: The edges to be reversed.
<br /><br />  Reverses the direction of the specified edges within the digraph. This operation is performed on the edge objects themselves, rather than their node IDs.
- `sorted(self)`: Sorts all elements within the digraph structure, ensuring an orderly arrangement of nodes, edges, and possibly diblobs.
  
GraphManager has also magic methods which enables comfortable work on the structure:
- `__setitem__`: Enables working with structure in new methods:
  
```python
"""
Note that maintaining the structure is covered by other methods. __set_item__ is used just for methods implementation.
For instance digraph_manager[('A', 'B')] = AB not implies that nodes 'A' and 'B' are connected in structure.
Edge object is just registered by GraphManager.

If you want to create correct edge use connect_nodes method  on structure without Edge.
"""
  


digraph_dict = {"B0": {}}
digraph_manager = DigraphManager(digraph_dict)
 
A = Node(node_id='A', diblob_id='B0', incoming_nodes=[], outgoing_nodes=[])
B = Node(node_id='B', diblob_id='B0', incoming_nodes=[], outgoing_nodes=[])
B1 = Diblob(children={}, diblob_id='B1', nodes=['A', 'B'], parent_id='B0')
AB = Edge(['A', 'B'])
 
digraph_manager['A'] = A
digraph_manager['B'] = B
digraph_manager['B1'] = B1
digraph_manager[('A', 'B')] = AB
```

- `__get_item__`: Enables retrieval of an object using its registered ID. This method simplifies accessing nodes, edges, or diblobs directly by their identifiers.
- `__contains__`: Checks if a specific ID is registered within the graph. This can be particularly useful for verifying the presence of a node, edge, or diblob without directly accessing the item.
- `__call__`: Facilitates operations such as diblob extraction, making the GraphManager more versatile. For instance, the following code snippet demonstrates how to use this method:
```python
digraph_dict = {
                "B0": {
                    "B2": {
                        "E": [{"B0": ["F"]}, {"B1": ["A"]}],
                        "C": ["D"],
                        "D": ["E", {"B0": ["F", "G"]}],
                    },
                    "G": [{"B1": ["A"]}, {"B2": ["D"]}],
                    "F": ["G", {"B1": ["B"]}],
                    "B1": {
                        "B": [{"B2": ["C", "D", "E"]}],
                        "A": ["B", {"B0": ["F"]}],
                    },
                },
                }

digraph_manager = DigraphManager(digraph_dict)
tools.display_digraph(digraph_manager('B1'))

```
returns 

```json
{
"B1": {
    "B": [{"B2": ["C", "D", "E"]}],
    "A": ["B", {"B0": ["F"]}],
},
}
```
Please note that outgoing edges are preserved. To remove them, utilize the `cut_outgoing_edges` function available in the `tools` module.

# Factory 
The Factory is designed to facilitate the creation of various types of digraphs from a given input digraph. It operates independently from the GraphManager to ensure separation of concerns, as the GraphManager is dedicated to managing its internal graph structure.
<br><br>
Edge digraphs and Bipartite digraphs can only be created from digraphs that consist solely of root diblobs.

## methods:
- `generate_edge_digraph(digraph_manager: DigraphManager, reduce_value: int = 0, delimiter: str = '|')`
  - `digraph_manager: DigraphManager`: The DigraphManager instance that serves as the foundation for constructing the edge digraph.
  - `reduce_value: int`: Specifies the reduction value used as a numerical delimiter.
  - `delimiter: str`: The delimiter employed for creating node IDs derived from edges.
<br><br> Enables the creation of an edge digraph, where edges are transformed into nodes:
<img width="1022" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/151e5f9b-35ee-4f43-8613-3c908880efd0">

In the example default `delimiter` and `reduce_value` was used. Delimiter add separator between node_ids during node_id creation in edge graph, reduce value enable cutting delimiter (for example if we use generate_edge_digraph second time in the graph on the right in the picture, we get for instance the node with node_id = `"A|C|C|B"` with default reduce value = 0, but `"A|C|B"` if reduce_value = 1 is set).

- `generate_bipartite_digraph(digraph_manager: DigraphManager)`
  - `digraph_manager: DigraphManager` - DigraphManager which is the base for bipartite digraph contruction.
 <br><br> enable bipartite digraph creation:

<img width="1028" alt="image" src="https://github.com/Zeleczek-kodowniczek/Diblob/assets/72871011/1f3a686e-c1ef-4a41-8fa2-58a67a83fd12">

- `generate_flow_digraph(digraph_manager: DigraphManager)`
  - `digraph_manager: DigraphManager` - DigraphManager which is the base for flow digraph contruction.
 <br><br> enable flow digraph creation (commonly used in control flow algorithm like the Ford-Fulkerson algorithm):

<img width="944" alt="image" src="https://github.com/JakubZelek/Diblob/assets/72871011/9739207a-73d9-4ca4-98c8-e41116a17509">

## Algorithms
In order to working with diblob explanation, DFS, DFSA and Dijkstra algorithms are created. 

- DFS - Deep first search alghoritm.
- DFSA - modification of the DFS (with the nodes visit time)
- DijkstraAlgorithm - the shortes paths between node and the others.

Algorithm use duck typing. GraphManager instance have to be delivered during creation. Then `run` methon can be used on selected node_id (in DijkstraAlgorithm `cost_function` as a dict can be also delivered)

Example of run:

 <br><br>
```python
from diblob import DigraphManager
from diblob.algorithms import DFS, DFSA, DijkstraAlgorithm

digraph_dict = {"B0": {"A": ["B", "F"],
                       "B": ["C", "D", "E"],
                       "C": ["D"],
                       "D": ["E", "F", "G"],
                       "E": ["F", "A"],
                       "F": ["G", "B"],
                       "G": ["A", "D"]}}

digraph_manager = DigraphManager(digraph_dict)

dfs = DFS(digraph_manager)
dfsa = DFSA(digraph_manager)
da = DijkstraAlgorithm(digraph_manager)

dfs.run('A')
dfsa.run('B')
da.run('C')
```
## Tools
Tools for diblob which are used for user friendly printing or cutting nodes in json.
Tools deliver following functions:
- `display_digraph(d: dict, indent=0)`: Enables printing dict in json format (work as print).
- `cut_outgoing_edges(digraph_manager, diblob_id: str)`: Cuts outgoing nodes of the Digraph (can be used with GraphManager `__call__`)
- `sort_outgoing_nodes_in_dict_repr(node_lst: list)`: Sorts outgoing nodes.
<br> Example: `['C', 'B', 'A', {'G1': ['A', 'C', 'B']}] -> ['A', 'B', 'C', {'G1': ['A', 'B', 'C']}]`
- `list_groupby`: Works like groupby from itertools (no need data to be sorted).

  
## Generators
Random digraphs can be generated using generators module. 
Digraphs which can be generated:
- random cycle
- random directed acyclic graph
- random strongly connected graph (as a sum of cycles)
- random graph as a combination of DAG and the others (injection)

example of usage can be found in notebooks: 
https://github.com/JakubZelek/Diblob/tree/main/notebooks

# Testing Criterions
The package enables to generate test suits for SESE digraphs based on the specific criterions.

The example of the usage will be presented on this particular digraphs:
<img width="800" alt="image" src="https://github.com/user-attachments/assets/c8b5b7c5-e823-4522-a4eb-0015082c8846">
## Node Coverage

The goal of this criterion is to cover all nodes in the graph, so we are looking for a test suit $P = [p_1, p_2, \dots, p_n]$, such that $\forall v \in V$, $\exists p \in P$ such that $v \in p$.


To generate test suit let's use `NodeCoverage` from `testing_criterions`: 
```python
from diblob.digraph_manager import DigraphManager
from testing_criterions.NodeCoverage import NodeCoverage

digraph_manager = DigraphManager({"B0": {"S": ["1"],
                                         "1": ["2", "3", "4"],
                                         "T": [],
                                         "6": ["1"],
                                         "4": ["5"],
                                         "3": ["5"],
                                         "5": ["6", "T"],
                                         "2": ["5"],
                                     }})
node_coverage = NodeCoverage(digraph_manager)
for test_case in node_coverage.get_test_cases():
   print(test_case)

```
The output is as follows:
```python
 ["S", "1", "2", "5", "6", "1", "2", "5", "T"],
 ["S", "1", "2", "5", "T"],
 ["S", "1", "3", "5", "T"],
 ["S", "1", "4", "5", "T"]
```
The algorithm working as follows:
- run DFS on 'S',
- run DijkstraAlgorithm on reversed graph on 'T',
- connect paths generathed from the first and second step appriopriatelly.

`node_coverage.get_test_cases()` is a generator. In effect, there is no need to generate entire test_suit at once, that's enable testers starting testing immediatelly - before he generate entire suit.
Note that the test case `["S", "1", "2", "5", "T"]` has all nodes from `["S", "1", "2", "5", "6", "1", "2", "5", "T"]`. In effect, it would be removed from test suit and node coverage criterion would be met. It could be easily done by the user accumulating test_cases and them removing overlapping ones, but then the user lose the effect of generator.

## Edge Coverage
In this criterion we want to cover all edges in the digraph (as a main criterion), so we are looking for a test suit $P = [p_1, p_2, \dots, p_n]$, such that $\forall e \in E$, $\exists p \in P$ such that $e \in p$.

Edge coverage use Chinese Postman Tour algorithm to generate optimal test suit for the following criterions:
- Minimal total cost of the test suit (weighted edges).
- Minimal number of test cases in the suit.
- Set number of test cases in the suit, minimize the cost.

Criterions and algorithms are described in this [papier](https://www.sciencedirect.com/science/article/pii/S0957417425008383?dgcid=author).
The example of the usage is as follows:

```python
from diblob.digraph_manager import DigraphManager
from testing_criterions.EdgeCoverage import EdgeCoverage

digraph_manager = DigraphManager({"B0": {"S": ["1"],
                                         "1": ["2", "3", "4"],
                                         "T": [],
                                         "6": ["1"],
                                         "4": ["5"],
                                         "3": ["5"],
                                         "5": ["6", "T"],
                                         "2": ["5"],
                                     }})
edge_coverage = EdgeCoverage(digraph_manager)

test_cases = edge_coverage.get_test_cases_minimal_number_of_test_cases(
    cost_function={("5", "6"): 10, ("6", "1"): 10}, default_cost=1
)

test_cases = edge_coverage.get_test_cases_minimal_total_cost(
    cost_function={("5", "6"): 10, ("6", "1"): 10}, default_cost=1
)

test_cases = edge_coverage.get_test_cases_set_number_of_test_cases(
    cost_function={("5", "6"): 10, ("6", "1"): 10}, default_cost=1, k=3
)
```
The outputs:

```python
#minimal_number_of_test_cases
[['S', '1', '3', '5', '6', '1', '2', '5', '6', '1', '4', '5', 'T']]
#minimal_total_cost
[['S', '1', '3', '5', 'T'], ['S', '1', '4', '5', '6', '1', '2', '5', 'T']]
#set_number_of_test_cases
[['S', '1', '4', '5', 'T'], ['S', '1', '2', '5', 'T'], ['S', '1', '3', '5', '6', '1', '2', '5', 'T']]
```
Note the argument applied to the functions:
  - `default_cost`: the default cost of all edges
  - `cost_function`: the costs of the edges (dict), override the `default_cost`
  - `k`: number of the test_cases in `get_test_cases_set_number_of_test_cases` method

## Constrained edge coverage

Can a set of walks from `s` to `t` cover **every directed edge** while respecting constraints on vertex visits? Each function returns `True` or `False`. Walks may repeat vertices and edges. The question concerns the existence of a suite, regardless of its size or cost.

| Walkthrough | Python function | What makes the decision possible? |
| --- | --- | --- |
| [1. NEGATIVE](#1-negative) | [`negative_edge_coverage`](src/diblob/side_algorithms/negative.py) | A different admissible walk can witness each edge. |
| [2. ONCE and MAX-ONCE](#2-once-and-max-once) | [`once_max_once_edge_coverage`](src/diblob/side_algorithms/once_max_once.py) | Only a bounded number of walks can use limited pairs. |
| [3. All five constraint types](#3-all-five-constraint-types) | [`constrained_edge_coverage`](src/diblob/side_algorithms/constrained_edge_coverage.py) | Track obligations within a walk and combine compatible walks across the suite. |

The problem definitions and the last-visit algorithm for NEGATIVE come from [Computational Complexity of Edge Coverage Problem for Constrained Control Flow Graphs](https://arxiv.org/abs/2602.18774). This branch extends the implementation to mixed constraints. The second function calls the third with three empty constraint families. Its walkthrough isolates the part of the algorithm that handles occurrence limits.

### Inputs and conventions

From a checkout of this branch, run `python -m pip install -e .` with Python 3.10 or later. Each Python example below runs independently. Pass an adjacency mapping or a `DigraphManager`. Use distinct vertices `s` and `t`, with no incoming edge at `s` and no outgoing edge at `t`. As in the paper, each vertex should lie on an `s`-to-`t` walk. Parallel copies of an edge count as one directed edge.

By default, an occurrence of `(x, y)` is a pair of positions **in the same walk** with `x` strictly before `y`. Adjacent positions count. For example, `x → a → x → y` contains two occurrences because both visits to `x` precede the same visit to `y`.

| Keyword | Requirement for each pair `(x, y)` |
| --- | --- |
| `negative` | No test contains the pair. |
| `once` | Exactly one occurrence across the entire suite. |
| `max_once` | At most one occurrence across the entire suite. |
| `positive` | At least one test contains the pair. |
| `always` | Every visit to `x` has a later visit to `y` in the same test. |

The examples and pseudocode use the default convention. [Literal mode](#literal-mode) explains how to require the nonempty fragments in the formal definitions.

In the bounds below, `n` and `m` count vertices and edges, and `k` counts distinct **typed** constraints. Fixed-parameter tractability (FPT) means a running time of the form `f(k) · poly(n + m)`. The exponent of the graph size is independent of `k`. The dependence on `k` can still be large.

### 1. NEGATIVE

**Can we find a legal walk for each edge?** With only forbidden pairs, combining legal walks never creates a violation. We can therefore collect edges from different walks, even if no single walk can cover them all.

#### Example with a merge

```mermaid
flowchart LR
    s --> a --> j
    s --> b --> j
    j --> u --> t
    j --> v --> t
```

Forbid `(a,u)` and `(b,v)`. The history at `j` matters. A walk arriving through `a` can only continue through `v`, while one arriving through `b` can only continue through `u`.

| Last visits to constrained vertices | A legal walk | Edges it covers |
| --- | --- | --- |
| `a, v` | `s → a → j → v → t` | `s → a`, `a → j`, `j → v`, `v → t` |
| `b, u` | `s → b → j → u → t` | `s → b`, `b → j`, `j → u`, `u → t` |

Together the walks cover all eight edges. Adding `(b,u)` rules out both possible prefixes of `j → u`.

```python
from diblob.side_algorithms import negative_edge_coverage

graph = {
    "s": ["a", "b"], "a": ["j"], "b": ["j"],
    "j": ["u", "v"], "u": ["t"], "v": ["t"], "t": [],
}
forbidden = [("a", "u"), ("b", "v")]
assert negative_edge_coverage(graph, "s", "t", forbidden)
assert not negative_edge_coverage(graph, "s", "t", forbidden + [("b", "u")])
```

#### Last visits step by step

1. **Guess which constrained vertices occur and in what order they occur for the last time.** Try every ordered subset of the internal constraint endpoints, including the empty subset. Place `s` first and `t` last. The order `s, a, v, t` divides the first walk into three phases.
2. **Reject impossible orders.** For a forbidden pair `(x,y)` with distinct endpoints, if both occur, the last `y` must precede the last `x`. For `(x,x)`, visiting `x` twice is forbidden.
3. **Protect future visits.** During a phase, a vertex whose last visit has passed cannot appear again. A future mark `x` may occur early only if it may repeat and none of its forbidden targets still has a scheduled visit. For instance, if `y` is still ahead, visiting `x` now would already violate `(x,y)`, even if the last `x` comes after `y`. Unconstrained internal vertices may repeat freely.
4. **Find all possible edges in the phase.** Search forward from the phase start and backward from its end through the permitted interior vertices. An edge `p → q` is usable if the forward search can reach `p` and the reverse search can reach `q` with the phase restrictions. In the first walk, the phase from `a` to `v` admits both `a → j` and `j → v`.
5. **Commit coverage only after every phase succeeds.** Any phase witness can then be joined to witnesses for the other phases. Accumulate the resulting edge sets across orders.

```text
Negative(G, s, t, forbidden)
    M ← internal endpoints of forbidden pairs
    free ← V(G) minus M and {s, t}
    uncovered ← E(G)
    for each ordered subset L of M
        order ← [s] followed by L followed by [t]
        skip this order if some forbidden x ≠ y both occur with x before y
        remaining ← vertices of L plus t
        covered ← empty set
        for each consecutive pair (a, b) in order
            I ← free plus each x in remaining such that
                 (x, x) is not forbidden and no forbidden (x, y) has y in remaining
            F ← vertices reachable from a with all interior vertices in I
            if b is unreachable under this rule
                abandon this order
            R ← vertices that can reach b with all interior vertices in I
            add to covered each edge (p, q) with
                p in F ∩ (I ∪ {a}) and q in R ∩ (I ∪ {b})
            remove b from remaining
        if every phase succeeded
            uncovered ← uncovered minus covered
        if uncovered is empty
            return true
    return false
```

**Why this is FPT.** With `r ≤ 2k` internal marks, there are `r! / (r-i)!` orders of length `i`. Summing over lengths gives fewer than `e · r!` orders. There are at most `r + 1` phases per order. Each uses two graph searches, an edge scan and checks on the constraints. A conservative time bound is `O(r! · (r + 1) · (n + m + k))` under standard set operations. Only one order is processed at a time, using `O(n + m + k)` space.

### 2. ONCE and MAX-ONCE

**Can the walks needed for different edges coexist?** Each ONCE or MAX-ONCE constraint gives the whole suite one allowed occurrence. ONCE also requires that occurrence to be used. Call these pairs *limited*. A walk that uses no limited pair is *neutral*.

#### A two-test example

```mermaid
flowchart LR
    s --> x --> i
    i --> a --> j
    i --> b --> j
    j --> u --> t
    j --> v --> t
```

Take `ONCE(x,u)` and `MAX-ONCE(x,v)`. Every test visits `x` and then exactly one of `u` and `v`. Write a two-bit mask in that order. A set bit means the walk has used the corresponding pair.

| Walk | Mask at `j` | Mask at `t` |
| --- | --- | --- |
| `s → x → i → a → j → u → t` | `00` | `10` |
| `s → x → i → b → j → v → t` | `00` | `01` |

The masks are disjoint, the ONCE bit is present, and the two walks cover every edge. Now insert a third branch `i → c → j`. Every edge still has an individually valid witness, but every walk takes just one branch. The two available uses cannot cover three branches.

```python
from diblob.side_algorithms import once_max_once_edge_coverage

graph = {
    "s": ["x"], "x": ["i"], "i": ["a", "b"],
    "a": ["j"], "b": ["j"], "j": ["u", "v"],
    "u": ["t"], "v": ["t"], "t": [],
}
limits = {"once": [("x", "u")], "max_once": [("x", "v")]}
assert once_max_once_edge_coverage(graph, "s", "t", **limits)

third = {**graph, "i": ["a", "b", "c"], "c": ["j"]}
assert not once_max_once_edge_coverage(third, "s", "t", **limits)

# Removing MAX-ONCE lets any number of neutral walks leave through v.
assert once_max_once_edge_coverage(third, "s", "t", once=[("x", "u")])
```

#### From individual walks to a suite

1. **Track occurrences on one walk.** At each vertex, remember whether each relevant first endpoint has appeared zero times, once or at least twice. On arrival at `y`, each earlier `x` creates an occurrence of `(x,y)`. Reject a transition that creates a second occurrence. Process arrivals before recording the new visit, so a pair `(x,x)` needs two distinct positions.
2. **Build the reachable product graph.** A product vertex is an original vertex together with this memory, including the used-pair mask. Different histories at the same vertex can have different continuations. Explore each reachable product vertex once, even when the input contains cycles.
3. **Separate neutral walks.** Search backwards from sink states with an empty mask. Every edge on a walk to one of these states can be covered without consuming a limited pair. With both limits in the example, neither exit is neutral. With just ONCE, the walks through `v` can cover all three branches.
4. **Select the remaining walks together.** Guess nonempty masks that are pairwise disjoint and whose union includes every ONCE bit. With `b` limited pairs, at most `b` walks in a feasible suite can have a nonempty mask. A single walk can use several bits. Keep considering additional compatible walks even after all ONCE bits are present, since a MAX-ONCE walk may be needed for coverage.
5. **Check the routes.** For each chosen mask, consider possible sequences of marked strongly connected components (SCCs) in the product graph. The [shared coverage check](#shared-coverage-check) decides whether these sequences allow the walks to cover the outstanding edges. In the example the masks stay feasible after adding `c`. The route check detects the failure.

```text
OnceMaxOnce(G, s, t, once, maxOnce)
    H ← reachable product tracking earlier visits and used limited pairs
    A ← reachable sink states of H
    discard product vertices that cannot reach A
    if any original edge has no surviving copy
        return false
    if no disjoint collection of sink masks includes every ONCE bit in its union
        return false

    N ← sink states with an empty mask
    R ← original edges minus edges on product walks ending in N
    if R is empty
        return true

    for each collection of disjoint nonempty sink masks covering ONCE
        for each choice of a marked SCC sequence per mask
            if RoutesCover(H, G, R, chosen sequences)
                return true
    return false
```

**Why this is FPT.** For `b = k` limited pairs, at most `b` first endpoints need three-valued counters and each limited pair needs one used bit in default mode. This gives at most `3^b · 2^b` memory states per vertex. Constructing the reachable product takes `2^O(b) · (n + m)` time, absorbing factors polynomial in `b`. The number of selected walks is bounded by `b`. The [route and profile bounds](#why-the-route-check-is-fpt) give total time `f(b) · poly(n + m)`, potentially much larger than the product construction alone.

### 3. All five constraint types

**Which obligations belong to a walk, and which belong to the suite?** NEGATIVE and ALWAYS restrict individual walks. POSITIVE requires a witness somewhere in the suite. ONCE and MAX-ONCE restrict both individual walks and how their occurrences can be shared across the suite.

#### A mixed example

Add a third branch and a third exit. Use `ONCE(x,u)`, `MAX-ONCE(x,v)`, `NEGATIVE(a,w)` and `ALWAYS(c,w)`. Require positive witnesses for `(a,u)`, `(b,v)` and `(c,w)`.

```mermaid
flowchart LR
    s --> x
    x --> a --> j
    x --> b --> j
    x --> c --> j
    j --> u --> t
    j --> v --> t
    j --> w --> t
```

| Walk | Limited pairs used | Positive pairs witnessed | What happens at the second choice? |
| --- | --- | --- | --- |
| `s → x → a → j → u → t` | `(x,u)` | `(a,u)` | Choosing `w` here would violate NEGATIVE. |
| `s → x → b → j → v → t` | `(x,v)` | `(b,v)` | The test uses the single allowed occurrence of `(x,v)`. |
| `s → x → c → j → w → t` | none | `(c,w)` | Visiting `w` discharges the obligation opened at `c`. |

The third walk is neutral even though it satisfies a positive constraint. Together the three walks cover all edges. Now also require `POSITIVE(b,u)`. Each of `(a,u)` and `(b,u)` has a witness in isolation. They require separate walks because `a` and `b` are on different branches. Both would use `(x,u)`, violating ONCE.

```python
from diblob.side_algorithms import constrained_edge_coverage

graph = {
    "s": ["x"], "x": ["a", "b", "c"],
    "a": ["j"], "b": ["j"], "c": ["j"], "j": ["u", "v", "w"],
    "u": ["t"], "v": ["t"], "w": ["t"], "t": [],
}
rules = {
    "negative": [("a", "w")], "always": [("c", "w")],
    "once": [("x", "u")], "max_once": [("x", "v")],
}
required = [("a", "u"), ("b", "v"), ("c", "w")]
assert constrained_edge_coverage(graph, "s", "t", positive=required, **rules)
assert not constrained_edge_coverage(
    graph, "s", "t", positive=required + [("b", "u")], **rules
)
```

#### From a product state to a global decision

1. **Advance the [constraint automaton](src/diblob/side_algorithms/_constraint_product.py).** Keep the limited-pair memory from Section 2. Reject a transition completing a forbidden pair. Record each witnessed positive pair. For ALWAYS, a visit to `y` clears the pending obligation for `(x,y)` and a visit to `x` opens it. Clear before opening so that `ALWAYS(x,x)` requires another visit. Reject sink states with obligations still open.
2. **Summarize accepting states.** The signature of a complete walk is `(U, P)`, the set of limited pairs used and the set of positive pairs witnessed. Keep the full product graph for routing. Different walks with the same signature may cover different edges.
3. **Use neutral witnesses first.** Accepting signatures with `U = ∅` can coexist. Remove their positive witnesses from the outstanding set. A reverse search from their sink states identifies the edges they can cover. In the example, `(c,w)` is already satisfied at this point.
4. **Check the outstanding obligations.** Start with the state `(∅, ∅)`. For each non-neutral signature, either skip it or add it if its limited pairs are disjoint from those already used. Store the union of used pairs and achieved positives. If no state satisfies every ONCE and outstanding POSITIVE constraint, reject. This is where the extra requirement `(b,u)` fails.
5. **Check coverage.** Discard product vertices with no accepting continuation. Check that every edge occurs on some admissible walk. If neutral walks cover all edges, the signature check suffices. Otherwise enumerate compatible choices of marked SCC sequences for the non-neutral walks and run the shared check below.

```text
Combined(G, s, t, constraints)
    H ← reachable product of G and the constraint automaton
    A ← sink states with no pending ALWAYS obligation
    N ← states in A with no limited pair used
    P ← required positive pairs minus those witnessed by N

    states ← {(∅, ∅)}
    for each distinct accepting signature (U, Q) with U nonempty
        next ← copy of states
        for each (used, achieved) in states
            if used ∩ U is empty
                add (used ∪ U, achieved ∪ (Q ∩ P)) to next
        states ← next
    if no state covers every ONCE pair and all of P
        return false

    discard product vertices that cannot reach A
    if any original edge has no surviving copy
        return false
    R ← original edges minus edges on product walks ending in N
    if R is empty
        return true
    for each choice of non-neutral marked SCC sequences whose signatures
        have disjoint used sets and together cover ONCE and P
        if RoutesCover(H, G, R, chosen sequences)
            return true
    return false
```

**Why this is FPT.** With `k` typed constraints, the automaton stores `O(k)` bits per history. The product has at most `2^O(k) · n` vertices and `2^O(k) · m` edges. With `b` limited pairs and `p` positive pairs, the signature check has at most `2^(b+p)` states. At most `b ≤ k` walks need individual routing. The full running time is `f(k) · poly(n + m)` by the argument below. If `b = 0`, every accepting walk is neutral, so the solver finishes after the obligation and reachability checks.

### Shared coverage check

The two solvers with occurrence limits still need to answer one question after selecting compatible signatures. **Can walks with these signatures cover all remaining edges at the same time?** This is the role of `RoutesCover` in both pseudocode listings. It summarizes several functions in [the combined solver](src/diblob/side_algorithms/constrained_edge_coverage.py).

#### Marked SCCs and profiles

1. **Mark the important vertices.** Mark `s`, `t` and all constraint endpoints in the original graph `G`. In the product graph `H`, a marked SCC contains at least one copy of a marked vertex. Contracting SCCs gives a directed acyclic graph (DAG). A walk can visit each component only once after contraction. The solver enumerates possible sequences of marked SCCs from the root to each accepting state, leaving the stretches between them unspecified.
2. **Cover edges inside visited marked SCCs.** Between any entry and exit of a strongly connected component, a walk can take detours to traverse every internal edge. This argument takes place in the product graph, so returning to a product vertex also restores its complete constraint state. Project the covered edges back to `G`.
3. **Group unmarked vertices in the original graph.** For an unmarked vertex `z`, compute the marks that can reach `z` and the marks reachable from `z`, without passing another mark in either direction. These two sets form its *profile*. In the ONCE example, `i, a, b, j` all have profile `({x}, {u,v})`. In the mixed example, `a, b, c` themselves are marked because they occur in constraints.
4. **Choose crossings.** An outstanding edge is a boundary edge if it touches a mark or joins distinct profiles. Enumerate product copies of these edges in an order consistent with each chosen SCC sequence. Use reachability for the gaps, stopping at the next marked SCC. When a gap lies inside a profile that still needs coverage, record its entry and exit vertices. Its automaton state stays fixed throughout the gap.

**Why a profile can be checked as a unit.** Suppose a neutral walk uses an internal edge of a profile between consecutive marks `p` and `q`. For any other edge in that profile, its tail is reachable from `p` and its head can reach `q` without crossing another mark. Substituting this detour preserves the sequence of marks and the automaton state at `q`. Thus neutral walks can cover every internal edge of the profile. The same detour argument applies inside a selected marked product SCC, where a walk can return to its starting product vertex. The profiles left for the dynamic program still need all their internal edges covered.

```text
RoutesCover(H, G, R, sequences)
    U ← R minus projected internal edges of the selected marked SCCs
    B ← edges of U touching a mark or joining distinct profiles
    if |B| exceeds the crossing bound below
        return false
    active ← profiles containing edges of U outside B
    for each choice of feasible crossing sequences for the selected walks
        if some edge in B is missing
            continue
        collect the fixed-endpoint segments in each active profile
        if CoverProfile succeeds for every active profile
            return true
    return false
```

#### Dynamic programming inside a profile

The [profile solver](src/diblob/side_algorithms/_profile_cover.py) takes a list of segments, each with a prescribed start and end. It contracts the SCCs of the subgraph induced by the profile. It retains each individual edge between components, even when two such edges connect the same pair of components.

Process the components in topological order. A *cut* separates processed components from those still ahead. Each segment has one slot containing either the edge on which it crosses the cut or an empty value. A segment crosses any given cut at most once. Two segments may share an edge.

```text
CoverProfile(profile, segments)
    D ← SCCs of the profile in topological order
    if any cut has more crossing edges than there are segments
        return false
    states ← {all slots empty}
    for each component C in D
        next ← empty set
        for each state in states
            identify segments starting in C or arriving at C
            reject this state if a segment due to end in C is absent
            reject this state if C has internal edges and no segment visits C
            clear the slots of segments ending in C
            for each assignment of outgoing edges to the other visiting segments
                keep the slots of segments passing over C unchanged
                if every outgoing edge of C is assigned at least once
                    add the resulting state to next
        states ← next
    return whether states contains the all-empty state
```

In the two-test example, consider the cut immediately before `j`. The edges `a → j` and `b → j` must both be crossed. Two segments from `i` to `j` can take one edge each. With `c → j` added, three distinct edges cross the cut, so two segments cannot cover them. Passing this width test alone is insufficient. The dynamic program also checks that the selected crossings connect the prescribed endpoints.

#### Why the route check is FPT

Let `h ≤ 2k + 2` be the number of marks. There are at most `h · 2^O(k)` marked product SCCs, since each contains a copy of a mark in some automaton state. Each of the `q ≤ k` selected walks visits each marked component at most once. Thus the number of possible marked SCC sequences and the total number `L` of marked SCC visits in a selection are bounded in terms of `k`.

Along an unmarked stretch, the set of preceding marks can only grow and the set of following marks can only shrink. Each mark can change each set at most once. At most `2h` profile changes are possible per stretch. Each marked SCC visit also allows one entering and one leaving edge. The implementation therefore skips a selection if the number of outstanding boundary edges exceeds `2h(L + q) + 2L`.

Each boundary edge has at most `2^O(k)` product copies. Between marked SCCs the solver searches over these bounded choices and uses graph reachability for the intervening gaps. This bounds the number of segments in terms of `k`. With `d` segments, a surviving cut has at most `d` crossing edges and at most `(d + 1)^d` slot assignments. The remaining graph traversals and scans have polynomial cost in the input size.

### Literal mode

All three functions accept `literal=True`. The formal decomposition `prefix · x · middle · y · suffix` then requires a vertex in each of the three fragments. A pair involving the source or sink cannot witness this pattern. For ONCE and MAX-ONCE, once a walk witnesses the pattern, the uniqueness check also counts adjacent ordered occurrences of that pair. For ALWAYS, each internal trigger needs a later internal target with a vertex in between.

```python
from diblob.side_algorithms import negative_edge_coverage

adjacent = {"s": ["x"], "x": ["y"], "y": ["t"], "t": []}
spaced = {**adjacent, "x": ["z"], "z": ["y"]}
pair = [("x", "y")]
assert not negative_edge_coverage(adjacent, "s", "t", pair)
assert negative_edge_coverage(adjacent, "s", "t", pair, literal=True)
assert not negative_edge_coverage(spaced, "s", "t", pair, literal=True)
```

For NEGATIVE alone, literal mode uses a separate product search. At `(v, F)`, the set `F` contains targets forbidden by visits strictly **before** `v`. Test each successor against `F` before adding the targets forbidden by `v`. This delay permits `x → y` while rejecting `x → z → y`. A reverse search from reachable sink states collects edges on legal walks. With `r` distinct forbidden targets there are at most `2^r` copies of each vertex and edge, giving `2^O(k) · (n + m)` time and space. The mixed solver and its ONCE wrapper handle literal mode inside their common automaton.

### Running the tests

After installing this branch and pytest, run the [constraint tests](tests/test_constrained_edge_coverage.py) from the repository root.

```sh
python -m pytest -q tests/test_constrained_edge_coverage.py
```

## NSwitch Coverage
NSwitch coverage is a software testing criterion that requires tests to cover all possible sequences of exactly N transitions between states in a system's control flow or state machine.

For example:
  - 1-Switch coverage ensures that every individual transition is tested (equivalent to edge coverage),
  - 2-Switch coverage ensures that every possible pair of consecutive transitions is tested (all adjacent edges),
  - etc.

The algorithm uses mechanism described in the same [papier](https://www.sciencedirect.com/science/article/pii/S0957417425008383?dgcid=author).

The strategy is as follows:
  - For chosen `n` create `DiblobFactory.generate_edge_digraph` recursively (n-1 times) and accumulate costs of edges,
  - Add 'S' and 'T' to keep the SESE graph requirements, set the cost of the new edges to `default_cost`,
  - Run EdgeCoverage algorithm for the generated digraph.

The example of the usage:

```python
from diblob.digraph_manager import DigraphManager
from testing_criterions.NSwitchCoverage import NSwitchCoverage

digraph_manager = DigraphManager({"B0": {"S": ["1"],
                                         "1": ["2", "3", "4"],
                                         "T": [],
                                         "6": ["1"],
                                         "4": ["5"],
                                         "3": ["5"],
                                         "5": ["6", "T"],
                                         "2": ["5"],
                                     }})
n_switch_coverage = NSwitchCoverage(digraph_manager)

test_cases = n_switch_coverage.get_test_cases_minimal_number_of_test_cases(
    cost_function={("5", "6"): 10, ("6", "1"): 10}, default_cost=1
)

print("Min number of test cases:", test_cases)
test_cases = n_switch_coverage.get_test_cases_minimal_total_cost(
    cost_function={("5", "6"): 10, ("6", "1"): 10}, default_cost=1
)
print("Min total cost:", test_cases)
test_cases = n_switch_coverage.get_test_cases_set_number_of_test_cases(
    cost_function={("5", "6"): 10, ("6", "1"): 10}, default_cost=1, k=5
)
print("Set number of test cases (3):", test_cases)
```
Note, that the methods are exactly the same as in the edge coverage (because in practice, the criterion is edge coverage on the modified graph). The result is as follows:
```python
#Min number of test cases:
[['S', '1', '3', '5', '6', '1', '3', '5', 'T'], ['S', '1', '4', '5', '6', '1', '4', '5', 'T'], ['S', '1', '2', '5', '6', '1', '2', '5', 'T']]
#Min total cost:
[['S', '1', '3', '5', '6', '1', '3', '5', 'T'], ['S', '1', '4', '5', '6', '1', '4', '5', 'T'], ['S', '1', '2', '5', '6', '1', '2', '5', 'T']]
#Set number of test cases (3):
[['S', '1', '2', '5', '6', '1', '3', '5', '6', '1', '4', '5', 'T'], ['S', '1', '3', '5', 'T'], ['S', '1', '4', '5', '6', '1', '2', '5', 'T'], ['S', '1', '4', '5', 'T'], ['S', '1', '2', '5', 'T']]
```
## Simple Cycle Coverage
The criterion require to cover all simple cycles in the SESE graph (cycles without repeated nodes)
The implementation uses [Johnson's Algorithm](https://arxiv.org/pdf/2105.10094) for simple cycles. The strategy is as follows:
  - Decompose the digraph into strongly connected components using Tarjan's algorithm,
  - Starting from 'S' go to the next cycle (going through the strongly connected components),
  - Try accumulate cycles until reach `max_number_of_cycles_in_single_test_case` going through the cycles. If it's not possible, go to 'T', yield the test case,
  - Go to 'T' if next cycle cannot be reached or `max_number_of_cycles_in_single_test_case` is achieved, yield the test case.

In effect, the solution returns the generator for test cases as in the Node Coverage criterion.
The example usage is as follows:

```python
from diblob.digraph_manager import DigraphManager
from testing_criterions.SimpleCycleCoverage import SimpleCycleCoverage

digraph_manager = DigraphManager({"B0": {"S": ["1"],
                                         "1": ["2", "3", "4"],
                                         "T": [],
                                         "6": ["1"],
                                         "4": ["5"],
                                         "3": ["5"],
                                         "5": ["6", "T"],
                                         "2": ["5"],
                                     }})
simple_cycle = SimpleCycleCoverage(digraph_manager)

for test_case in simple_cycle.get_test_cases(maksimal_number_of_cycles=1):
   print(test_case)

for test_case in simple_cycle.get_test_cases(maksimal_number_of_cycles=5):
   print(test_case)

```

The results are as follows:

```python
#maksimal_number_of_cycles=1
["S", "1", "2", "5", "6", "1", "2", "5", "T"],
["S", "1", "3", "5", "6", "1", "2", "5", "T"],
["S", "1", "4", "5", "6", "1", "2", "5", "T"]

#maksimal_number_of_cycles=5
["S", "1", "2", "5", "6", "1", "3", "5", "6", "1", "4", "5", "6", "1", "2", "5", "T"]
```
  
In the first scenario, where algorithm find the cycle, immediatelly go to the 'T', In the second scenatio, it try to accumulate 5 simple cycles,
because in the graph there is just 3 simple cycles and entire graph can be covered with the single test_case, the one test_case is returned.

## Simple Paths Coverage
The Simple Path is a path, that cannot be extended backward or forward, and does not contain repeated nodes.

The Algorith uses [Johnson Algorithm](https://arxiv.org/pdf/2105.10094) for cycles on the modified graph (just first iteration of the Jonson's algorithm, on added node).
The strategy for simple paths generation is as follows:
  - for every node, construct new digraph adding one artificial node and connect it appropriately with the candidates for simple cycles,
  - Run the modified Jonson's Algorithm (only one iteration),
  - Remove artificial node and yield simple path.

In effect, there is a generator for simple paths in the graphs. Test suit is constructed as follows:
  - If the simple path starts with 'S' and ends in 'T', yield simple path,
  - If not, Starting from 'S' go to the next simple path,
  - Try to accumulate simple paths until reach `max_number_of_simple_path_in_single_test_case` going through the simple cycles. If it's not possible, go to 'T' and yield,
  - Go to 'T' if the next simple path cannot be reached or `max_number_of_simple_path_in_single_test_case` is achieved, yield the simple path.

In effect we obtained the generator for Simple Paths.
The example usage is as follows:
```python
from diblob.digraph_manager import DigraphManager
from testing_criterions.SimplePathsCoverage import SimplePathsCoverage

digraph_manager = DigraphManager({"B0": {"S": ["1"],
                                         "1": ["2", "3", "4"],
                                         "T": [],
                                         "6": ["1"],
                                         "4": ["5"],
                                         "3": ["5"],
                                         "5": ["6", "T"],
                                         "2": ["5"],
                                     }})

simple_path = SimplePathsCoverage(digraph_manager)

print("max_number_of_simple_paths_in_single_test_case=1")
for test_case in simple_path.get_test_cases(max_number_of_simple_paths_in_single_test_case=1):
   print(test_case)

print()
print("max_number_of_simple_paths_in_single_test_case=3")
for test_case in simple_path.get_test_cases(max_number_of_simple_paths_in_single_test_case=3):
   print(test_case)

```
The result is as follows:

```python
max_number_of_simple_paths_in_single_test_case=1
['S', '1', '2', '5', '6', '1', '2', '5', 'T']
['S', '1', '2', '5', 'T']
['S', '1', '3', '5', '6', '1', '2', '5', 'T']
['S', '1', '3', '5', 'T']
['S', '1', '4', '5', '6', '1', '2', '5', 'T']
['S', '1', '4', '5', 'T']
['S', '1', '2', '5', '6', '1', '2', '5', 'T']
['S', '1', '2', '5', '6', '1', '3', '5', 'T']
['S', '1', '2', '5', '6', '1', '4', '5', 'T']
['S', '1', '4', '5', '6', '1', '2', '5', 'T']
['S', '1', '4', '5', '6', '1', '3', '5', 'T']
['S', '1', '3', '5', '6', '1', '2', '5', 'T']
['S', '1', '3', '5', '6', '1', '4', '5', 'T']
['S', '1', '2', '5', '6', '1', '3', '5', 'T']
['S', '1', '2', '5', '6', '1', '4', '5', 'T']

max_number_of_simple_paths_in_single_test_case=3
['S', '1', '2', '5', 'T']
['S', '1', '2', '5', '6', '1', '2', '5', 'T']
['S', '1', '3', '5', 'T']
['S', '1', '4', '5', 'T']
['S', '1', '4', '5', '6', '1', '2', '5', 'T']
['S', '1', '2', '5', '6', '1', '4', '5', 'T']
['S', '1', '4', '5', '6', '1', '3', '5', '6', '1', '2', '5', '6', '1', '3', '5', '6', '1', '4', '5', 'T']
['S', '1', '2', '5', '6', '1', '3', '5', '6', '1', '2', '5', '6', '1', '4', '5', 'T']
    
```

## Prime Paths Coverage
The Prime Path Coverage criterion is described in the following [papier](https://arxiv.org/abs/1809.08446).
This is the combination of Simple Paths Coverage and Simple Cycle Coverage.

The example usage is as follows:

```python
from diblob.digraph_manager import DigraphManager
from testing_criterions.PrimePathCoverage import PrimePathCoverage

digraph_manager = DigraphManager({"B0": {"S": ["1"],
                                         "1": ["2", "3", "4"],
                                         "T": [],
                                         "6": ["1"],
                                         "4": ["5"],
                                         "3": ["5"],
                                         "5": ["6", "T"],
                                         "2": ["5"],
                                     }})
prime_path = PrimePathCoverage(digraph_manager)

for test_case in prime_path.get_test_cases(1):
   print(test_case)

```
With the result as a combination of  Simple Paths Coverage and Simple Cycle Coverage:

```python
['S', '1', '2', '5', '6', '1', '2', '5', '6', '1', '2', '5', 'T'],
['S', '1', '3', '5', '6', '1', '3', '5', '6', '1', '2', '5', 'T'],
['S', '1', '4', '5', '6', '1', '4', '5', '6', '1', '2', '5', 'T'],
['S', '1', '2', '5', '6', '1', '2', '5', 'T'],
['S', '1', '2', '5', 'T'],
['S', '1', '3', '5', '6', '1', '2', '5', 'T'],
['S', '1', '3', '5', 'T'],
['S', '1', '4', '5', '6', '1', '2', '5', 'T'],
['S', '1', '4', '5', 'T'],
['S', '1', '2', '5', '6', '1', '2', '5', 'T'],
['S', '1', '2', '5', '6', '1', '3', '5', 'T'],
['S', '1', '2', '5', '6', '1', '4', '5', 'T'],
['S', '1', '4', '5', '6', '1', '2', '5', 'T'],
['S', '1', '4', '5', '6', '1', '3', '5', 'T'],
['S', '1', '3', '5', '6', '1', '2', '5', 'T'],
['S', '1', '3', '5', '6', '1', '4', '5', 'T'],
['S', '1', '2', '5', '6', '1', '3', '5', 'T'],
['S', '1', '2', '5', '6', '1', '4', '5', 'T']
```
Note, that the test_cases are also get from generator (there is no need to generate entire test_suit at one) In this case is very usefull, because the number of prime paths grows very fast.

## Acyclic Path Coverage (NPATH)
The NPath Coverage is a metric, that enable to extend simple paths with:
- Cycles with common node in the path for n=2,
- Cycles with common edge in the path for n=3,
- etc.

The algorithm is as follows:
- generate new digraph with `DiblobFactory.generate_edge_digraph` recursively (run `n-1` times), in effect, if we enable common nodes for n=2, we remove them with operation and just looking for Simple Paths (and so on)
- Run Simple Path Criterion.

The example usage is as follows:

```python
from diblob.digraph_manager import DigraphManager
from testing_criterions.NPathCoverage import NPathCoverage

digraph_manager = DigraphManager({"B0": {"S": ["1"],
                                         "1": ["2", "3", "4"],
                                         "T": [],
                                         "6": ["1"],
                                         "4": ["5"],
                                         "3": ["5"],
                                         "5": ["6", "T"],
                                         "2": ["5"],
                                     }})
n_paths = NPathCoverage(digraph_manager, n_paths=2)

for test_case in n_paths.get_test_cases(max_number_of_n_paths_in_single_test_case=1):
   print(test_case)

```

The result is as follows:

```python
['S', '1', '4', '5', '6', '1', '2', '5', 'T']
['S', '1', '4', '5', '6', '1', '3', '5', 'T']
['S', '1', '4', '5', 'T']
['S', '1', '2', '5', '6', '1', '3', '5', 'T']
['S', '1', '2', '5', '6', '1', '4', '5', 'T']
['S', '1', '2', '5', 'T']
['S', '1', '3', '5', 'T']
['S', '1', '3', '5', '6', '1', '2', '5', 'T']
['S', '1', '3', '5', '6', '1', '4', '5', 'T']
```
## Future Works
Future Works

Planned improvements for Diblob include:

  - New testing criteria will be added to expand coverage options (heuristics for NP-Complete problems)
  - Algorithms will be improved and optimized for better performance and scalability.
  - Documentation will be extended, including more examples and detailed explanations.

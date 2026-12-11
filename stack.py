from node import Node


class Stack:
    def __init__(self):
        # the top points to the first node in the linked list
        self.top = None

    def is_empty(self):
        return self.top is None

    def push(self, name, line):
        # add the new node at the front so it becomes the top
        new_node = Node(name, line)
        new_node.next = self.top
        self.top = new_node

    def peek(self):
        # return the top node without removing it
        return self.top

    def pop(self):
        if self.top is None:
            return None

        # move the top to the next node, then detach the old top
        removed_node = self.top
        self.top = removed_node.next
        removed_node.next = None

        return removed_node

import unittest

from enterprise_gis_agent.contracts import ContractError, validate, validate_proposal


class ContractTests(unittest.TestCase):
    def test_unknown_field_is_rejected(self):
        with self.assertRaises(ContractError):
            validate({"service": "x", "extra": 1}, {"service": {"type": "string"}})

    def test_bool_is_not_accepted_as_int(self):
        with self.assertRaises(ContractError):
            validate({"users": True}, {"users": {"type": "int", "min": 1}})

    def test_range_and_required_are_checked(self):
        schema = {"users": {"type": "int", "min": 1, "max": 10, "required": True}}
        with self.assertRaises(ContractError):
            validate({}, schema)
        with self.assertRaises(ContractError):
            validate({"users": 11}, schema)
        self.assertEqual(validate({"users": 5}, schema), {"users": 5})

    def test_tool_proposal_needs_exact_shape(self):
        validate_proposal({"action": "tool", "tool": "list_services", "args": {}})
        with self.assertRaises(ContractError):
            validate_proposal({"action": "tool", "tool": "list_services"})
        with self.assertRaises(ContractError):
            validate_proposal({"action": "finish", "summary": "extra"})


if __name__ == "__main__":
    unittest.main()

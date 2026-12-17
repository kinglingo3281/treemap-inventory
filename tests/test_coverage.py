import unittest
from ground.coverage import blocked,plan,scenario,visibility


class Coverage(unittest.TestCase):
    def test_visibility(self):
        self.assertTrue(blocked([0,0],[2,2],[1,0,2,1]))
        self.assertFalse(blocked([0,0],[0,2],[1,0,2,1]))
        self.assertEqual(visibility([8,0],[[0,1],[1,1]],[],3),"unknown")

    def test_offset(self):
        result=plan(scenario(),6)
        self.assertEqual(result["suggested"],[dict(route="offset",walk_m=6,potential_margin_m=4)])
        self.assertFalse(result["without_plan"])
        self.assertTrue(all(i["status"]=="clear" for i in result["intervals"] if i["side"]=="right"))

    def test_budget(self):
        result=plan(scenario(),5)
        self.assertFalse(result["suggested"])
        self.assertTrue(result["without_plan"])

    def test_unsafe_path(self):
        data=scenario()
        data["returns"]["bad"]=[[0,2],[30,2]]
        with self.assertRaises(ValueError):
            plan(data,30)

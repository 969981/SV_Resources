import unittest
from scripts.resource_pipeline.SVNativeIconUIAudit import display_index_candidate

class IconUIAuditTest(unittest.TestCase):
    def test_personal_codes_and_flag(self):
        for flag in (0,1,2,3):
            for gender in range(3):
                for both in (False,True):
                    for code in range(5):
                        if code == 3:
                            base = 6
                        elif code == 1 or (gender == 0 and both):
                            base = 2
                        elif code == 2 or (gender == 1 and both):
                            base = 4
                        else:
                            base = 0
                        self.assertEqual(display_index_candidate(code,gender,both,flag),base+(flag&1))
    def test_distinct_bit(self):
        self.assertEqual(display_index_candidate(0,0,True,1),3)
        self.assertEqual(display_index_candidate(0,1,True,0),4)
        self.assertEqual(display_index_candidate(0,0,False,1),1)

if __name__=="__main__":
    unittest.main()

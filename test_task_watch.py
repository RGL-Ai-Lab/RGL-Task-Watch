import unittest
from task_watch import phase,observe
RUN={"LoadState":"loaded","ActiveState":"activating","SubState":"start","Result":"success","ExecMainStatus":"0","InvocationID":"a"*32,"NRestarts":"0"}
DONE={**RUN,"ActiveState":"inactive","SubState":"dead","ExecMainCode":"1","ExecMainExitTimestampMonotonic":"100"}
class Tests(unittest.TestCase):
    def test_running(self):self.assertEqual(phase(RUN),"RUNNING")
    def test_success(self):self.assertEqual(phase(DONE),"SUCCESS")
    def test_partial(self):self.assertEqual(phase({**DONE,"ExecMainStatus":"3"}),"FAILED")
    def test_unknown(self):self.assertEqual(phase({}),"UNKNOWN")
    def test_idle(self):self.assertEqual(phase({**DONE,"ExecMainExitTimestampMonotonic":"0"}),"IDLE")
    def test_dedup(self):
        old,e=observe({},DONE,None,100,0);self.assertEqual(e,["SUCCESS"])
        new,e=observe(old,DONE,None,101,0);self.assertEqual(e,[])
    def test_stall(self):
        old,e=observe({},RUN,[10,20],100,60)
        old,e=observe(old,RUN,[10,20],161,60);self.assertEqual(e,["POSSIBLE_STALL"])
        old,e=observe(old,RUN,[10,20],222,60);self.assertEqual(e,[])
        old,e=observe(old,RUN,[11,20],223,60);self.assertEqual(e,[])
        old,e=observe(old,RUN,[11,20],284,60);self.assertEqual(e,["POSSIBLE_STALL"])
    def test_no_counter_no_warning(self):
        old,e=observe({},RUN,None,100,60);self.assertEqual(observe(old,RUN,None,200,60)[1],[])
    def test_restart(self):
        old,e=observe({},RUN,[1,2],100,0)
        self.assertIn("RESTART",observe(old,{**RUN,"NRestarts":"1"},[1,2],101,0)[1])
    def test_new_invocation(self):
        old,e=observe({},DONE,None,100,0)
        self.assertEqual(observe(old,{**DONE,"InvocationID":"b"*32},None,101,0)[1],["SUCCESS"])
if __name__=="__main__":unittest.main()

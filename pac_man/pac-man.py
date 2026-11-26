"""
entry point: checks the argument, starts the app
"""


try:
    import sys
    
except BaseException as e:
    print(e,file=sys.stderr)
    sys.exit(1)

class Runner():
    """
    class entry point for the pac-man modul
    """
    def __init__(self,file_name:str)-> None:
        self.file_name = file_name
    @staticmethod
    def check_arg()->None:
        """
        function check that exactaly 1 argument passed
        """
        if len(sys.argv) != 3:
            print("Program must take exactly ",end='',file=sys.stderr)
            print("one argument: a configuration file ",file=sys.stderr)
            sys.exit(1)
    def check_file(self)->None:
        """
        function check that the file is .json and we can open it
        """
        if not self.file_name.endswith('.json'):
            print("File config should be .json",file=sys.stderr)
            sys.exit(1)
        try:
            with open(self.file_name):
                ...
        except OSError as e:
            print("File config problem",file=sys.stderr)
            print(e,file=sys.stderr)
            sys.exit(1)
if __name__=="__main__":
    try:
        Runner.check_arg()
        run:Runner = Runner(sys.argv[2])
        run.check_file()

        
    except Exception as e:
        print(e,file=sys.stderr)
import sys;sys.path.insert(0,'scripts')
import img_cmd,img_nsc,img_com,img_logo,os
img_cmd.run(); im,L=img_logo.run(); f=img_nsc.run(); img_logo.full(f,L); f.save(); img_com.run().save(); img_com.more(); img_logo.icon()
import subprocess; subprocess.check_call([sys.executable,'scripts/img_tsc.py'])
import movie
if not os.path.exists('_out/'+movie.P) or os.path.getmtime('_out/'+movie.P)<os.path.getmtime('scripts/movie.py'): movie.run()

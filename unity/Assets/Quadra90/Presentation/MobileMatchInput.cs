using Quadra90.Core;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.EnhancedTouch;
using Touch=UnityEngine.InputSystem.EnhancedTouch.Touch;

namespace Quadra90.Presentation
{
    // Diagnostic HUD and real multi-finger input. Layout is normalized against
    // Screen.safeArea; final art, haptics and physical device validation pending.
    public sealed class MobileMatchInput : MonoBehaviour
    {
        [SerializeField] private MatchPrototypeView view;
        private readonly TouchControls controls=new TouchControls();
        private Rect safe;
        private bool paused,suspended;
        private int observedUser=-1;
        private GUIStyle buttonStyle,scoreStyle;
        public void Bind(MatchPrototypeView source)=>view=source;
        private void OnEnable(){EnhancedTouchSupport.Enable();Touch.onFingerDown+=Down;Touch.onFingerMove+=Move;Touch.onFingerUp+=Up;}
        private void OnDisable(){Touch.onFingerDown-=Down;Touch.onFingerMove-=Move;Touch.onFingerUp-=Up;EnhancedTouchSupport.Disable();Clear();}
        private void Clear(){controls.Clear();if(view!=null)view.SetIntent(Vector2.zero,false);}
        private void OnApplicationPause(bool value){suspended=value;Clear();}
        private void OnApplicationFocus(bool value){if(!value)Clear();}
        private Vec2 Local(Vector2 p)=>new Vec2((p.x-safe.x)/Mathf.Max(1,safe.height),(p.y-safe.y)/Mathf.Max(1,safe.height));
        private void Refresh()
        {
            safe=Screen.safeArea;if(safe.height<1)safe=new Rect(0,0,Screen.width,Screen.height);
            controls.Layout(safe.width/Mathf.Max(1,safe.height));
            int current=view!=null&&view.Ready?view.Model.User:-1;
            if(current!=observedUser){observedUser=current;controls.CancelAction();}
            controls.SetContext(view!=null&&view.Ready&&!paused&&!suspended?TouchControls.ForMatch(view.Model):ControlContext.Disabled);
        }
        private void Down(Finger f){Refresh();controls.Down(f.index,Local(f.currentTouch.screenPosition),Time.unscaledTimeAsDouble);}
        private void Move(Finger f){controls.Move(f.index,Local(f.currentTouch.screenPosition));}
        private void Up(Finger f)
        {
            Refresh();
            var touch=f.currentTouch;
            Dispatch(controls.Up(f.index,Local(touch.screenPosition),Time.unscaledTimeAsDouble,touch.phase==UnityEngine.InputSystem.TouchPhase.Canceled));
        }
        private void Dispatch(MobileCommand c)
        {
            if(view==null||!view.Ready||c.Action==MobileAction.None)return;
            if(c.Action==MobileAction.Switch)
            {
                int best=view.Model.SuggestedSwitch();
                if(best>=0)view.QueueSwitch(best);return;
            }
            view.QueueAction(c.Action.ToString().ToLowerInvariant(),new Vector2((float)c.Aim.X,(float)c.Aim.Y),c.Power);
        }
        private void Update()
        {
            Refresh();
            if(view==null||!view.Ready||paused||suspended)return;
            Vec2 dir=controls.Direction;bool run=controls.Sprint;
            var k=Keyboard.current;
            if(k!=null&&controls.StickId<0)
            {
                dir=new Vec2((k.dKey.isPressed?1:0)-(k.aKey.isPressed?1:0),(k.wKey.isPressed?1:0)-(k.sKey.isPressed?1:0)).Limit(1);
                run=run||k.leftShiftKey.isPressed;
                void Key(bool pressed,MobileAction action){if(pressed)Dispatch(new MobileCommand(action,dir,.6));}
                Key(k.jKey.wasPressedThisFrame,TouchControls.ActionAt(controls.Context,0));
                Key(k.kKey.wasPressedThisFrame,TouchControls.ActionAt(controls.Context,1));
                Key(k.lKey.wasPressedThisFrame,TouchControls.ActionAt(controls.Context,2));
                Key(k.tabKey.wasPressedThisFrame,MobileAction.Switch);
            }
            view.SetIntent(new Vector2((float)dir.X,(float)dir.Y),run);
        }
        private Rect Area(Vec2 center,double r)
        {
            float x=safe.x+(float)center.X*safe.height,y=safe.y+(float)center.Y*safe.height;
            float side=(float)(2*r)*safe.height;
            return new Rect(x-side/2,Screen.height-y-side/2,side,side);
        }
        private static string Label(MobileAction a)
        {
            switch(a){case MobileAction.Pass:return "PASSE";case MobileAction.Through:return "ENFIA";case MobileAction.Loft:return "ALTO";case MobileAction.Shoot:return "CHUTE";case MobileAction.Tackle:return "DESARME";case MobileAction.Slide:return "CARRINHO";case MobileAction.Switch:return "TROCAR";case MobileAction.Sprint:return "CORRER";default:return "";}
        }
        private void RematchChoices()
        {
            float width=Mathf.Min(safe.width*.86f,safe.height*1.18f), x=safe.center.x-width*.5f;
            float top=Screen.height-safe.center.y-safe.height*.15f, row=safe.height*.08f;
            GUI.Box(new Rect(x,top,width,row),"NOVA PARTIDA  ·  DIFICULDADE DA MÁQUINA",scoreStyle);
            float gap=safe.height*.02f, item=(width-2*gap)/3;
            if(GUI.Button(new Rect(x,top+row+gap,item,row),"TRANQUILO",buttonStyle))StartOfflineRematch(OpponentDifficulty.Relaxed);
            if(GUI.Button(new Rect(x+item+gap,top+row+gap,item,row),"NORMAL",buttonStyle))StartOfflineRematch(OpponentDifficulty.Standard);
            if(GUI.Button(new Rect(x+(item+gap)*2,top+row+gap,item,row),"DESAFIO",buttonStyle))StartOfflineRematch(OpponentDifficulty.Challenging);
        }
        private void StartOfflineRematch(OpponentDifficulty difficulty)
        {
            if(view.StartRematch(difficulty)){Clear();observedUser=-1;}
        }
        private void OnGUI()
        {
            if(view==null||!view.Ready)return;
            if(buttonStyle==null){buttonStyle=new GUIStyle(GUI.skin.box){alignment=TextAnchor.MiddleCenter,wordWrap=true};scoreStyle=new GUIStyle(GUI.skin.box){alignment=TextAnchor.MiddleCenter};}
            buttonStyle.fontSize=Mathf.Max(10,Mathf.RoundToInt(safe.height*.021f));scoreStyle.fontSize=Mathf.RoundToInt(safe.height*.029f);
            var m=view.Model;int seconds=(int)m.MatchSeconds;
            string time=m.Phase==MatchPhase.HalfTime?"INTERVALO":m.Phase==MatchPhase.Finished?"FIM":$"{seconds/60:00}:{seconds%60:00}";
            GUI.Box(new Rect(safe.x+12,Screen.height-safe.yMax+8,safe.height*.66f,safe.height*.065f),$"Q90   {m.Score[0]} - {m.Score[1]}   {time}",scoreStyle);
            if(m.Phase==MatchPhase.Finished){RematchChoices();return;}
            if(GUI.Button(new Rect(safe.xMax-safe.height*.15f,Screen.height-safe.yMax+8,safe.height*.13f,safe.height*.065f),paused?"VOLTAR":"PAUSA"))
            {paused=!paused;Clear();view.Pause(paused);}
            if(paused)return;
            Vec2 center=controls.StickId>=0?controls.Origin:new Vec2(.21,.20);
            GUI.Box(Area(center,TouchControls.StickRadius),"",buttonStyle);
            GUI.Box(Area(center+controls.Direction*.07,.038),"",buttonStyle);
            for(int i=0;i<5;i++)
            {
                var a=TouchControls.ActionAt(controls.Context,i);if(a==MobileAction.None)continue;
                var old=GUI.color;if(a==controls.Held||a==MobileAction.Sprint&&controls.Sprint)GUI.color=new Color(.7f,.95f,.55f,1);
                GUI.Box(Area(controls.Center(i),TouchControls.ButtonRadius),Label(a),buttonStyle);
                GUI.color=old;
            }
        }
    }
}

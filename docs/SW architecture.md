# Robot states

Robot own's' its own state. It has two level state control. Upper layer controls robot's state.
Lower layer controls ROS2 Nodes lifecycle states.

Robot states:
 - Unconfigured
 - Idle
 - Manual
 - Scan
 - Auto_nav
 - Error

 ROS2 Node lifecycle states:
 - Unconfigured
 - Inactive
 - Active

User can change robot's state from Control application running in tablet.

Control App's state change buttons explained:

Color codes in state change buttons:
 - Green means currently active state
 - Dark grey means possible next active state
 - Light Gray means disabled, not possible next state

1) Robot is powered ON.

2) Robot sends status update to Control app. Control app shows status on the screen.
   All status buttons are light gray and disabled on the screen.

3) Robot goes to inactive lifecycle state. Idle status button turns green on
   the screen. Manual button is enabled and turns dark grey.

4) User pushes Manual button on the screen. Robot moves to Manual state. Manual button
   turns green. Idle, Scan and Auto_nav buttons turn dark gray. Stop button is enabled.

5 Alt Scan) User pushes Scan button on the screen. Robot moves to Scan state. Scan button
   turns green. Idle and Manual buttons turn dark gray. Auto_nav button turns light gray.
   Stop button remains enabled.

5 Alt Auto_nav) User pushes Auto_nav button on the screen. Robot moves to Auto_nav state.
   Auto_nav button turns green. Idle and Manual buttons turn dark gray. Scan button turns
   light gray. Stop button remains enabled.

5 Alt Manual) User can return to Manual from Scan or Auto_nav. From Manual, the user can
   select Scan or Auto_nav.

5 Alt Stop/Idle) User pushes Stop or Idle. The app sends an IDLE request. Stop turns red
   while the request is being handled. Robot moves to Idle, lifecycle nodes move to Inactive,
   Idle turns green and Stop becomes disabled.

6) On Error robot goes to Error state. Robot cannot move. Idle status button turns dark
   grey on the screen. Manual, Scan, Auto_nav and Stop buttons turn light grey.

Robot's behavior in different states:

UNCONFIGURED

    Robot is waiting to be configured

IDLE

    Robot is configured but not actively observing environment
    Robot does not send ToF proximity sensor data to Nav2 packet
    Robot cannot send pictures to AI

MANUAL/SCAN/AUTO_NAV

    Robot is actively observing environment and is able to run but is not necessary moving
    Robot sends ToF proximity sensor data to Nav2 packet
    Robot sends odometer data to localization packet
    Robot sends IMU sensor data to localization packet
    Robot sends pictures to AI from camera facing to current move direction

ERROR

    Robot is stopped but it still can be observe environment
    Robot can send ToF proximity sensor data to Nav2 packet
    Robot can send pictures to AI
    DriverNode is inactive, so motors, wheel odometry and IMU publishing are disabled

Scan and Auto_nav behavior is not implemented yet. The state manager already supports entering
these states, but entering them does not start scanning or autonomous navigation by itself.


Robot own's its state. State is published from Robot to Control Application in Tablet via Zenoh Pub/Sub messages.
ROS2 topics use std_msgs/msg/String. The JSON text is transported as a CDR-encoded ROS2 String
between the Zenoh-ROS2 bridge and the Control App.

• LCManagerNode publishes robot/status-topic (JSON tai ROS2 massage) when state changes and once per second.

json
{
  "current_state": "MANUAL",
  "allowed_transitions": ["IDLE", "SCAN", "AUTO_NAV"],
  "error_message": ""
}

• Control app changes 'current_state' -button green.
• Control app changes 'allowed_transitions' -buttons dark grey and activates them.
• All other buttons Control app changes to light greys and disables them.
• Stop is an action button, not a robot state. It is enabled in Manual, Scan and Auto_nav
  and sends an IDLE request.

State change request from Control App in tablet to Robot via Zenoh Pub/Sub

When user presses an enabled state button, Control app publishes a state change request to
control/set_state:

json
{
  "target_state": "MANUAL"
}

LCManagerNode checks whether the transition is allowed and changes the lifecycle node states.
The result is visible in the next robot/status message. If the request is rejected, the robot
keeps publishing its current state.

# Self made ROS2 packages
- Robot_bringup
- Websocket
- Safety
- ProximitySensor
- PowerControl
- ODOMeter
- LightControl
- LCManager
- Driver
- Camera

# Self made ROS2 Nodes
- WebsocketNode
- SafetyNode
- ProximitySensorNode
- PowerControlNode
- ODOMeterNode
- LightControlNode
- LCManagerNode
- DriverNode
- CameraNode

# Imported ROS2 packages
- Nav2
- robot_state_publisher
- ekf_robot_localization

# Node descriptions

##  SafetyControlNode

  Published topics:
   -  robot/cmd_vel
      Publishes drive commands to driver node

  Subscribed topics:
   - control/cmd_vel_manual
      Subscribes manual control commands coming from Control app

   - ai/cmd_vel_ai
      Subscribes AI control commands coming from AI server

   - robot/power/alert
      Subscribes Power alerts coming from power control node

## ProximitySensorNode

  Published topics:
   - robot/tof/front_left
      Publishes front_left state ToF sensor data to robot_state_publisher and ekf_robot_localization nodes

   - robot/tof/front_right
      Publishes front_right state ToF sensor data to robot_state_publisher and ekf_robot_localization nodes

   - robot/tof/back_left
      Publishes back_left state ToF sensor data to robot_state_publisher and ekf_robot_localization nodes

   - robot/tof/back_right
      Publishes back_right state ToF sensor data to robot_state_publisher and ekf_robot_localization nodes

  Subscribed topics:
    - None

## PowerControlNode

  Published topics:
   - robot/power/battery_status
      Publishes robot's battery status. Joystick and Control are consumers

   - robot/power/shutdown
      Publishes robot shutdown down command. Driver is consumer

   - robot/power/alert
      Publishes power alert. Diver node is consumer

  Subscribed topics:
   - robot/connection/status
      Subscribes connection status from websocket node

   - robot/power/battery_voltage
      Subscribes battery voltage form driver node

## ODOMeterNode

  Published topics:
   - robot/odom_wheel
      Publishes odometer data to to EKF filter node (robot_localization)

  Subscribed topics:
   - robot/wheel_encoders
      Publishes motors encoder sensor data from driver node

## LightControlNode

  Published topics:
   - robot/lights_status
      Publishes driving lights status to Control App

  Subscribed topics:
   - control/cmd_lights
      Subscribes driving lights state command from Control App

## LCManagerNode

  Published topics:
   - robot/status
      Publishes robot's state to Control App

  Subscribed topics:
   - control/set_state
      Subscribes robot state change command form Control App

   - robot/safety/error
      Subscribes error from safety node

## DriverNode

  Published topics:
   - robot/power/battery_voltage
      Publishes battery voltage data to power control node

   - robot/wheel_encoders
      Publishes motor encoder sensor data to odometer node

   - robot/imu/data_raw
      Publishes imu data to EKF filter node (robot_localization)

  Subscribed topics:
   - robot/cmd_vel
      Subscribes command for robot speed setting from websocket

   - robot/cmd_vel
      Subscribes command for robot speed setting from safety node

   - robot/power/alert
      Subscribes power alert from power control node

   - robot/power/shutdown
      Subscribes power shutdown from power control node

## CameraNode

  Published topics:
   - robot/camera/front
      Publishes front camera pictures to AI and to Control App

   - robot/camera/back
      Publishes back camera pictures to AI and to Control App

  Subscribed topics:
   - control/camera
      Subscribes which camera should be active from Control App


## Nav2

Nav2 ei tiedä etukäteen mitään antureistasi, vaan sinun on määriteltävä sille "observation_sources" (havaintolähteet), joiden perusteella se piirtää esteet kartalle.

src/robot_bringup/config/nav2_params.yaml

Sieltä löytyy kaksi karttaa: local_costmap (lähiympäristö, väistää esteitä reaaliajassa) ja global_costmap (koko reitinsuunnittelukartta).
Molempien alta löytyy obstacle_layer (tai voxel_layer), jossa topikki määritellään.


2. Tärkeä huomio koodistasi (header.frame_id)

Koodissasi oleva rivi header.frame_id = f'tof_{self.name}_link' ei ole topikin nimi, vaan koordinaatiston nimi (TF-linkki).
• Topikin nimi (/tof/front_left) määritellään siellä, missä kutsut create_publisher(...).
• frame_id (tof_front_left_link) kertoo Nav2:lle, missä kohtaa robottia kyseinen sensori fyysisesti sijaitsee. Jotta Nav2 osaa piirtää PointCloud2-pisteet oikeaan paikkaan robotin ympärille, tämän täsmälleen saman nimen (tof_front_left_link) täytyy löytyä robotin URDF-tiedostosta (jonka robot_state_publisher julkaisee).

Pikamuistilista ToF-sensoreiden kytkemiseen:

1. Julkaisija (ProximityNode): create_publisher(PointCloud2, 'robot/tof/front_left', 10)
2. Vastaanottaja (nav2_params.yaml): topic: robot/tof/front_left ja data_type: "PointCloud2" (sekä local_costmap että global_costmap alle, jos haluat esteiden näkyvän molemmissa).
3. Sijainti (URDF): Varmista, että URDF-tiedostossa on linkki nimeltä tof_front_left_link.


Valmis nav2_params.yaml

Voit tallentaa tämän suoraan src/robot_bringup/config/nav2_params.yaml -nimelle. Käytän tässä ObstacleLayer-lisäosaa, joka on 2D-navigoinnissa kevyempi ja luotettavampi ToF-antureille kuin raskaampi 3D VoxelLayer.

yaml tiedosto oli tässä.


Tärkeät kohdat, jotka kannattaa tarkistaa ennen ajoa:

1. robot_radius ja inflation_radius: Muuta 0.20 vastaamaan oikean robottisi sädettä (tai käytä footprint: "[[x1,y1], [x2,y2], ...]" jos robotti on selkeästi suorakaiteen muotoinen). inflation_radius (turvavyöhyke) täytyy aina olla hieman suurempi kuin robotin säde.
2. obstacle_max_range: Asetin sen nyt 1.5 metriin. Jos ToF-anturisi kantama on esimerkiksi 2 tai 4 metriä, nosta tätä arvoa hieman anturin maksimikantamaa pienemmäksi (esim. 2 metrin anturille 1.8), jotta kohina äärikantamalla ei piirrä haamuesteitä.
3. Mihin Nav2 lähettää ajo-ohjeet? Nav2 julkaisee nopeuskäskyt oletuksena topikkiin /cmd_vel. Jos moottoriohjaimesi kuuntelee topikkia robot/cmd_vel, se täytyy joko ohjata uudelleen (remap) launch-tiedostossa tai muuttaa moottoriohjain kuuntelemaan suoraan /cmd_vel-topikkia.

Koska sinulla ei ole tässä versiossa LiDARia eikä valmista karttaa (SLAM), nav2_params.yaml-tiedostoon pitää tehdä yksi kriittinen muutos, jotta Nav2 suostuu käynnistymään ja ajamaan pelkällä odometrialla ja ToF-antureilla.

Mitä pitää muuttaa nav2_params.yaml-tiedostoon ilman LiDARia?

Oletuksena global_costmap odottaa staattista karttaa (static_layer), jonka yleensä tuottaa LiDAR + SLAM. Koska sinulla ei sitä ole, Nav2 jää odottamaan /map-topikkia ikuisesti eikä lähde liikkeelle.
Muuta global_costmap-osio tiedostossa tähän muotoon (eli poista static_layer ja muuta kartta rullaavaksi rolling_window: true aivan kuten local_costmap):

global_costmap:
  global_costmap:
    ros__parameters:
      update_frequency: 1.0
      publish_frequency: 1.0
      global_frame: odom          # <-- Muutettu 'map' -> 'odom', koska ei ole SLAM-karttaa
      robot_base_frame: base_link
      use_sim_time: False
      rolling_window: true        # <-- LISÄTTY: Kartta liikkuu robotin mukana
      width: 10                   # <-- LISÄTTY: 10x10 metrin alue robotin ympärillä
      height: 10
      robot_radius: 0.20
      resolution: 0.05
      plugins: ["obstacle_layer", "inflation_layer"] # <-- Poistettu 'static_layer'
      
      obstacle_layer:
        # ... pidä ne 4 ToF-anturia täällä täsmälleen samalla tavalla ...

(Muista vaihtaa myös bt_navigator-kohdasta global_frame: odom, jotta koko järjestelmä toimii puhtaasti EKF:n odom-koordinaatistossa ilman erillistä map-tasoa).

Miksi tämä setup on loistava ponnahduslauta?

• Kevyt ja selkeä: Neljä ToF-anturia + EKF (enkooderit + IMU) riittää mainiosti siihen, että robotti osaa liikkua sisätiloissa pisteestä A pisteeseen B ja väistää tuolit sekä seinät.
• Helppo laajentaa: Kun myöhemmin kytket kameran AI-serverille (esim. tunnistamaan esineitä tai ihmisiä), AI voi lähettää robotille suoraan koordinaattipisteen (/goal_pose), ja tämä rakentamasi Nav2-pohja ajaa robotin sinne automaattisesti ToF-antureilla esteitä väistellen.
• Sama koodi toimii jatkossa: Jos joskus päätät kaivaa sen LiDARin komerosta tai hankit syvyyskameran seuraavaan robottiin, tämä koko EKF + Nav2 -runko on jo valmiina – lisäät vain uuden anturin observation_sources-listaan.



Toteutusriskit
- Safety-virhe odottaa käynnissä olevan tilasiirtymän loppuun ennen driverin pysäyttämistä.
- Nodejen todellista lifecycle-tilaa ei kysytä, vaan sitä seurataan paikallisilla boolean-arvoilla. Managerin uudelleenkäynnistys voi siksi rikkoa synkronoinnin.
- Epäonnistuneen lifecycle-siirtymän jälkeen ERROR → IDLE ei palauta virheeseen joutunutta nodea hallitusti.
- JSON, joka on kelvollinen mutta ei objekti, voi kaataa callbackin.
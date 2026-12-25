using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

public class LightController : MonoBehaviour
{
    [SerializeField] private AudioClip _toggleClip;
    [SerializeField] private AudioSource _playerAudioSource;
    [SerializeField] private InputActionReference _toggleLightAct;
    [SerializeField] private Light _spotLight;
    [SerializeField] private Image _nightImage;

    private bool _doLight;

    private void OnEnable()
    {
        _toggleLightAct.action.Enable();
        _toggleLightAct.action.performed += ToggleLight;
    }

    private void OnDisable()
    {
        _toggleLightAct.action.Disable();
        _toggleLightAct.action.performed -= ToggleLight;
    }

    private void ToggleLight(InputAction.CallbackContext context)
    {
        _doLight = !_doLight;

        _spotLight.enabled = !_doLight;
        _nightImage.enabled = _doLight;

        _playerAudioSource.PlayOneShot(_toggleClip);
    }
}

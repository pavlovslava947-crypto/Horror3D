using UnityEngine;

public class ScreemerTrigger : MonoBehaviour
{
    [SerializeField] private GameObject _screemerPrefab;
    [SerializeField] private AudioClip _screemerClip;
    [SerializeField] private AudioSource _screemerSource;
    [SerializeField] private Transform _screemerSpawnPoint;
    [SerializeField] private CameraLooker _cameraLooker;

    private bool _doScreemer;
    private GameObject _screemer;

    private void OnTriggerEnter(Collider other)
    {
        if (other.CompareTag("Player"))
        {
            GameObject screemer = Instantiate(_screemerPrefab, _screemerSpawnPoint.position, Quaternion.identity);

            _screemerSource.clip = _screemerClip;
            _screemerSource.Play();

            _screemer = screemer;

           _doScreemer = true;
            _cameraLooker.enabled = false;
        }
    }

    private void OnTriggerExit(Collider other)
    {
        _doScreemer = false;
        _cameraLooker.enabled = true;

        gameObject.SetActive(false);
    }

    private void Update()
    {
        if (!_doScreemer) return;

        _cameraLooker.LookAt(_screemer.transform);
    }
}
